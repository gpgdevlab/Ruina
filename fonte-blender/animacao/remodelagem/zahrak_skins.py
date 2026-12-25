"""As skins do ZAHRAK com modelo próprio. O corpo, a pegada, a corrente e o tamanho do balde e da lâmina são os do zahrak.py, que é lido em trechos
(cada "# ------" dele é um): o golpe acerta igual.
  cheia  Guardião da Cheia: o poço transbordou. O sol da máscara está inteiro, com os raios em volta do capuz; manto comprido e encharcado, balde de cobre com água até a boca
  seco   Poço Seco: a máscara quebrou e mostra o queixo, o turbante desenrolou, a roupa virou faixa rasgada, a corrente enferrujou e o balde furado perde areia
uso: python zahrak_skins.py <cheia|seco> <thor.blend> <saida.blend>"""
import sys, re, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
SK, _e, _s = sys.argv[1:4]; sys.argv = ["zahrak.py", _e, _s]
TRECHO = re.split(r"(?m)^(?=# -{20,})", open(A + "/zahrak.py").read().replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", "pass"))
CORPO, MASCARA, TURBANTE, TUNICA, FAIXA, SAIA, BOTAS, OMBRO_, CORRENTE, LAMINA = range(10); CHEIA = SK == "cheia"
def troca(k, *pares):
    for a, b in pares: assert a in TRECHO[k], (k, a); TRECHO[k] = TRECHO[k].replace(a, b)
def roda(k): exec(compile(TRECHO[k], "zahrak[%d]" % k, "exec"), globals())
if not CHEIA: troca(CORPO, ('"upperarm": .57, "lowerarm": .66, "spine_03": .76, "spine_02": .80, "spine_01": .82', '"upperarm": .50, "lowerarm": .60, "spine_03": .70, "spine_02": .71, "spine_01": .74'))      # secou junto com o poço
roda(CORPO)
# as cores que valem são as rampas do pxchar_zahrak.py; estas só ajudam a olhar o modelo
CORES = dict(manto=(.05, .16, .26), manto_e=(.02, .07, .13), veste=(.10, .36, .42), onda=(.62, .86, .84), cobre=(.70, .32, .18), cobre_e=(.34, .13, .09), cobre_c=(.96, .62, .42), agua=(.16, .58, .74), agua_c=(.72, .94, .96),
             trapo=(.52, .47, .40), trapo_e=(.27, .23, .20), trapo_c=(.72, .67, .57), barba=(.55, .54, .54), ferrugem=(.42, .18, .08), ferrugem_c=(.66, .34, .14), po=(.88, .70, .40), pele_c=(.48, .30, .21))
m_ = {k: mat(k, c) for k, c in CORES.items()};
def fio_que_cai(nome, ponto, comp, larg, mats, peso, fim=.35):
    """água ou areia que sai do balde: uma tira solta presa só em cima. Cai sempre para baixo, mesmo com o balde rodando"""
    NL_, NC_ = 8, 3; ex = un(V(-ponto[1] + B0[1], ponto[0] - B0[0], 0)); G = [[ponto + ex * (x - .5) * larg + V(0, 0, -comp * q) for x in np.linspace(0, 1, NC_)] for q in np.linspace(0, 1, NL_)]
    pano(nome, G, "balde", lambda p: {"balde": 1.}, [1, 0, 0, 0, 0, 0, 0, 0], folga=.006, vento=0., bate=(), peso=peso, dobra=.02, dentro=0., inercia=.5); q = np.linspace(0, 1, 30); w = np.interp(q, [0, .12, .6, 1], [1., .62, .55, fim]) * (1 + .12 * np.sin(q * 23)); us = np.linspace(-1, 1, 7)
    veste(nome, nome, 1 + us[None, :] * w[:, None], np.tile(q[:, None], (1, 7)) * (NL_ - 1), larg * .55, mats, 0, 0, 0, pinta_=lambda u, q_: 1 if len(mats) > 1 and abs(u - .75 - .12 * math.sin(q_ * 3)) < .30 else 0)
if CHEIA:
    # ------------------------------------------------------------ máscara de sol inteiro: disco cheio, dois cortes para os olhos e a coroa de raios por fora do capuz
    man, man2, vst, ond, agu, agc = (m_[k] for k in ("manto", "manto_e", "veste", "onda", "agua", "agua_c")); ouro = bro3; bro, bro2, bro3 = m_["cobre"], m_["cobre_e"], m_["cobre_c"]; are, are2, oc, oc2, cal = vst, man2, man, man2, man2; zin = m_["onda"]
    pinta("Corpo", [pele, man2, man2, vst], cor_corpo); D["cabeca"].data.materials[0] = man2; tm = TRECHO[MASCARA]; TRECHO[MASCARA] = tm[:tm.index("VS = .50")]; roda(MASCARA)
    VS = .50; SU, SV = .80, .43; disco = lambda f, r, e: masc(SU * r * math.cos(f), VS - SV * r * math.sin(f), e + .004)
    peca("sol_c", tubo([disco(math.radians(f), 1., .006) for f in np.linspace(0, 360, 49)], [.0085], 6, .7), bro, "head", True)
    peca("sol_m", fora_de(np.array([[disco(math.radians(f), r, .004 + .016 * (1 - r * r)) for f in np.linspace(0, 360, 37)] for r in (.001, .35, .65, .90)]), CR_, .004), ouro, "head", True)
    peca("fenda", [q for s in (-1, 1) for q in fora_de(np.array([[masc(s * u, VS + d_ * .050 * math.sin(math.pi * min(1, (u - .10) / .50 * .92 + .06)) ** .5 - .10 * u, .024 - .010 * u * u) for u in np.linspace(.12, .58, 13)] for d_ in (-1, 0, 1)]), CR_, .004)], vaz, "head", True)
    peca("borda_m", tubo([masc(u, v, .003) for u, v in [(-1, v) for v in np.linspace(.04, .97, 16)] + [(u, .985) for u in np.linspace(-.9, .9, 9)] + [(1, v) for v in np.linspace(.97, .04, 16)]], [.0075], 6, .8), bro2, "head", True)
    # ------------------------------------------------------------ capuz pesado de água, caído atrás, com a borda grossa em volta da máscara
    AB = lambda el: float(I(el, [-46, -20, 10, 34, 48, 56], [70, 76, 78, 66, 40, 0])); G = []
    for el in (90, 76, 64, 56, 48, 40, 30, 18, 6, -8, -22, -34, -46, -56):
        a0 = AB(el); G.append([couro_cab(a, el, .028 + .060 * max(0, -math.cos(math.radians(a))) ** 1.6 * math.exp(-((el - 6) / 36) ** 2) + .055 * float(suave(-18, -50, el)) + .0065 * math.sin(math.radians(a) * 9 + el * .10) * float(suave(60, 10, el)))[0] for a in np.linspace(a0, 360 - a0, 73)])
    G = np.array(G)
    for _ in range(8): x_ = np.pad(G, ((1, 1), (0, 0), (0, 0)), mode="edge"); G = (x_[:-2] + x_[1:-1] * 2 + x_[2:]) / 4
    peca("capuz", fora_de(G, CR_, .012), man, "head", True); bd = [G[i, 0] for i in range(len(G) - 3, 2, -1)] + [G[i, -1] for i in range(3, len(G) - 2)]; peca("capuz_b", tubo(bd, [.013], 7, .9), vst, "head", True)
    H = []
    for i, f in enumerate(np.linspace(8, 172, 11)):      # raios: compridos e curtos, um sim, um não. Saem de trás da borda do capuz
        k = len(bd) - 1; p = np.array(bd[int(round(k * (1 - (f - 8) / 164 * .72 - .14)))]); o = un(V((p - CR_)[0], 0, (p - CR_ + V(0, 0, .02))[2])); o = un(o + V(0, .30 + .95 * abs(o[0]), 0)); L_ = .165 if i % 2 == 0 else .105; s_ = un(np.cross(o, un(p - CR_) if abs(o[0]) > .35 else Y_)); q0 = p - o * .012 + V(0, .004, 0); w_ = .032 if i % 2 == 0 else .024
        VV = [q0 + s_ * w_, q0 - V(0, .009, 0), q0 - s_ * w_, q0 + V(0, .009, 0), q0 + o * L_]; H.append((np.array(VV), [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], i % 2))
    peca("raios", H, [ouro, bro], "head")
    # ------------------------------------------------------------ túnica, murça em cima dos ombros e o fecho do manto
    tt = TRECHO[TUNICA]; TRECHO[TUNICA] = tt[:tt.index("ata(\"debrum\"")]; troca(TUNICA, ("(P[:, 2] > .960), .010, are", "(P[:, 2] > .960), lambda P: .012 + .046 * np.exp(-((P[:, 2] - 1.14) / .13) ** 2), are")); roda(TUNICA); peca("gola", [(*tubo([V(k * .105 * math.cos(f), -.032 + k * .098 * math.sin(f), z + .030 * math.sin(f)) for f in np.linspace(0, 2 * math.pi, 33)], [r_], 8, .9), i) for i, (k, z, r_) in enumerate(((1.10, 1.548, .032), (.90, 1.592, .032)))], [man, vst], {"spine_03": .55, "neck_01": .45}, True)
    alisa("tunica", lambda P: (P[:, 2] > 1.15).astype(float), 24, .5)
    lim = lambda P: 1.365 + .070 * np.clip((.02 - P[:, 1]) / .10, 0, 1) + .03 * np.clip((np.abs(P[:, 0]) - .10) / .12, 0, 1)
    casca("murca", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r", "neck_01"]) & (P[:, 2] > lim(P) - .02) & (np.abs(P[:, 0]) < .350), .026, man, apara=16); alisa("murca", lambda P: np.ones(len(P)), 22, .5)
    C.tr = so_tronco("Corpo", "tunica", "murca"); xs, zs = np.linspace(-.125, .125, 15), np.linspace(1.500, 1.030, 24); BF = bvh("Corpo", "tunica", "murca")      # escapulário: pano reto do pescoço ao cinto, na linha do ponto mais saltado
    ye = np.array([[(lambda q: q[0].y if q[0] else -.12)(BF.ray_cast(Vector((x, -.5, z)), Vector((0, 1, 0)))) for x in xs] for z in zs]); fr_ = ye.min(1); al = [min(I(z, [zs[j], zs[i]], [fr_[j], fr_[i]]) for i in range(24) for j in range(i, 24) if zs[j] <= z <= zs[i]) for z in zs]
    GE = np.array([[V(x, min(al[i] + 1.9 * x * x, ye[i, k]) - .012, z) for k, x in enumerate(xs)] for i, z in enumerate(zs)]); peca("escapulario", fora_de(GE, V(0, 0, 1.2), .010), man, PT, True)
    for k_ in (0, 14): peca("esc_b%d" % k_, tubo(GE[:, k_] + [0, -.004, 0], [.0085], 6, .8), ond, PT, True)
    C.tr = so_tronco("Corpo", "tunica", "murca"); fe = GE[4, 7] + V(0, -.012, 0); peca("fecho", [(*bola(fe, (.040, .014, .040), 14, 8), 0), (*tubo([fe + V(math.cos(f) * .046, 0, math.sin(f) * .046) for f in np.linspace(0, 2 * math.pi, 21)], [.0085], 6), 1)] + [(*tubo([fe + V(math.cos(f) * r, 0, math.sin(f) * r) for r in (.050, .070)], [.008, .003], 5), 2) for f in np.arange(8) * math.pi / 4], [bro3, bro2, bro], "spine_03", True)
    C.tr = so_tronco("Corpo", "tunica"); fai, fai2 = m_["cobre_e"], cou; roda(FAIXA); fc = tronco(-84, 1.045, .040); peca("fivela", [(*tubo([fc + V(math.cos(f) * .040, 0, math.sin(f) * .040) for f in np.linspace(0, 2 * math.pi, 21)], [.010], 6), 0)], bro, CIN, True)
    # ------------------------------------------------------------ saia com ondas na barra; e o manto, que é o que muda a silhueta: do ombro à canela, escuro embaixo de tão molhado
    troca(SAIA, ("[are, are2, oc]", "[vst, man, ond]"), ("2 if f3(u) - 1.05 < q < f3(u) - .62 else 1 if u < .32 or q > f3(u) - .16 else 0", "2 if abs(q - f3(u) + 1.5 + .26 * math.sin(u * 5.2)) < .20 else 1 if u < .32 or q > f3(u) - .80 + .22 * math.sin(u * 5.2 + 1) else 0"), ("peso=2.2", "peso=3.")); roda(SAIA)
    NL, NC = 13, 13; OMB = lambda p: {"spine_03": .75, "clavicle_l": .25 * float(suave(-.12, .12, p[0])), "clavicle_r": .25 * float(1 - suave(-.12, .12, p[0]))}; COMP = 1.10
    G = np.array([[elipse(g_, 1.450 - COMP * q, I(q, [0, .16, .45, 1], [.170, .212, .250, .310]), I(q, [0, .16, .45, 1], [.128, .172, .225, .300]), -.015) for g_ in np.linspace(6, 186, NC)] for q in np.linspace(0, 1, NL)])
    pano("manto", G, "spine_03", OMB, [1, .70, .14, .035, .012, .006, .004, .003, .002, .002, .001, .001, .001], folga=.030, vento=.35, bate=("tronco", "bracos", "pernas"), peso=3.4, dobra=.13, dentro=.25, inercia=.14)
    us = np.linspace(0, NC - 1, 97); rg = np.random.default_rng(8); fim = .97 - .035 * np.abs(np.sin(us * 1.9)); gota = np.zeros(97)
    for c_ in range(5, 95, 9): gota = np.maximum(gota, rg.uniform(.02, .05) * np.clip(1 - np.abs(np.arange(97) - c_) / 1.8, 0, 1))
    fim = np.minimum(fim + gota, 1.); mol = lambda u: (NL - 1) * (.70 + .05 * math.sin(u * 2.1) + .025 * math.sin(u * 5.3)); fu = lambda u: float(I(u, us, fim)) * (NL - 1)
    veste("manto", "manto", np.tile(us, (60, 1)), np.linspace(0, 1, 60)[:, None] * fim * (NL - 1), .012, [man, man2, vst, agc], 0, 1, 1, desloca=.004, pinta_=lambda u, q: 3 if q > fu(u) - .22 and fu(u) > .965 * (NL - 1) else 2 if u < .40 or u > NC - 1.40 or abs(q - mol(u)) < .13 else 1 if q > mol(u) else 0)
    cou2 = man2; gaze = vst; roda(BOTAS)
    # ------------------------------------------------------------ corrente limpa de tanto molhar e o balde de cobre cheio
    fer = m_["cobre_e"]; troca(CORRENTE, (", 5, 1., b)", ", 5, 1., b)"), ('zin, "balde", True)', 'm_["cobre_c"], "balde", True)')); roda(CORRENTE); fer = mat("ferro", (.30, .28, .30)); D["volta_c"].data.materials[0] = D["elos"].data.materials[0] = m_["cobre"]
    zt = BC_ + .012; Pa, Fa = torno(B0, Z_, [(zt - .012, .104), (zt, .106), (zt + .016, .092), (zt + .026, .055), (zt + .028, .010)], 20); H = [(Pa, Fa, 0)]; rg = np.random.default_rng(5)
    for a_, r_, w_, z_ in ((.4, .085, .030, .030), (2.2, .078, .034, .040), (3.4, .092, .026, .026), (4.6, .070, .036, .046), (5.6, .095, .022, .022)): H.append((*bola(B0 + V(r_ * math.cos(a_), r_ * math.sin(a_), zt + z_ * .5), (w_, w_, w_ * .75), 9, 6), 1))
    for a_ in (math.pi, 3.9, 5.5): H.append((*tubo([B0 + V(r * math.cos(a_), r * math.sin(a_), z) for r, z in ((.095, zt + .006), (.122, zt - .004), (.127, zt - .040), (.122, zt - .085 - .03 * (a_ > 4)))], [.020, .017, .013, .005], 6, .6), 1 if a_ != 3.9 else 0))
    peca("agua", H, [agu, agc], "balde", True); fio_que_cai("transborda", B0 + V(-.128, -.012, zt - .010), .40, .044, [agu, agc], 1.4, .12); roda(LAMINA); M.cfg["solta_do_braco"] = ["saia_l", "saia_r"]
else:
    tra, tra2, tra3, bar, fg, fg2, po, pel2 = (m_[k] for k in ("trapo", "trapo_e", "trapo_c", "barba", "ferrugem", "ferrugem_c", "po", "pele_c")); are, are2, oc, oc2 = tra, tra2, tra2, tra2; fer = fg; rg = np.random.default_rng(3)
    pinta("Corpo", [pele, pele, cal, pele], lambda c, d: 0 if d[:5] in ("calf_", "foot_") else cor_corpo(c, d)); D["cabeca"].data.materials[0] = pele
    # ------------------------------------------------------------ máscara partida: ficou a testa com o meio sol e a fenda; a quebra desce da bochecha de cá até o queixo do lado de lá
    QB = lambda u: float(I(u, [-1, -.82, -.66, -.45, -.30, -.08, .10, .30, .46, .70, 1], [.585, .640, .585, .665, .600, .680, .620, .800, .740, .960, .90]))
    tm = TRECHO[MASCARA]; TRECHO[MASCARA] = tm.replace("G = np.array([[masc(u, v) for u in us_] for v in vs_])", "us_ = np.linspace(-1, 1, 81); G = np.array([[masc(u, v * QB(u)) for u in us_] for v in vs_])").replace("(P[:, 2] < 1.835)", "(P[:, 2] < 1.835) & (P[:, 2] > 1.706)")
    troca(MASCARA, ("((.36, .575), (.24, .640), (.12, .705))", "((.34, .570),)"), ("[(-1, v) for v in np.linspace(.04, .97, 16)] + [(u, .985) for u in np.linspace(-.9, .9, 9)] + [(1, v) for v in np.linspace(.97, .04, 16)]", "[(-1, v) for v in np.linspace(.04, .585, 9)]")); roda(MASCARA)
    peca("quebra", tubo([masc(u, QB(u), .001) for u in np.linspace(-1, 1, 61)], [.0060], 5, .9), bro2, "head"); RA = lambda L, r: tubo([masc(u, v, .0065) for u, v in L], [r, r * .8, r * .4], 5, .6)
    peca("rachas", [RA([(-.45, .660), (-.52, .56), (-.44, .47), (-.56, .38), (-.50, .29)], .0065), RA([(-.56, .38), (-.70, .33), (-.80, .24)], .0050), RA([(.10, .62), (.16, .53), (.06, .44), (.12, .33), (.02, .24)], .0060)], vaz, "head")
    # barba curta e grisalha: a mandíbula inteira, com fios desiguais no queixo
    BQ = bvh("cabeca"); casca("barba", "cabeca", lambda P, o: (P[:, 2] < 1.647 + .045 * np.clip((np.abs(P[:, 0]) - .030) / .035, 0, 1)) & (P[:, 1] < -.020), .006, bar, apara=10); H = []
    for i in range(170):
        a = math.radians(rg.uniform(-80, 80)); d = V(math.sin(a), -math.cos(a), 0); z = rg.uniform(1.626, 1.646); q = BQ.ray_cast(Vector(V(0, -.070, z) + d * .4), Vector(-d))
        if q[0] is not None: p = np.array(q[0]); c = rg.uniform(.022, .078) * (1.25 - abs(a) * .5); H.append(tubo([p - d * .004, p + d * .010 + V(0, 0, -c * .5), p + d * .004 + V(0, 0, -c)], [.0085, .0070, .0015], 5, .8))
    peca("barba_f", H, bar, "head", True)
    # ------------------------------------------------------------ o turbante desenrolou: três voltas frouxas, a cabeça raspada aparecendo e duas pontas compridas soltas
    peca("turbante", [(*tubo([couro_cab(a, el + inc * math.cos(math.radians(a - gi)), e)[0] for a in np.linspace(-180, 180, 40)], [r], 8, .62, V(0, 0, 1)), m) for el, inc, gi, r, e, m in ((2, 36, 8, .028, .030, 1), (19, 27, -14, .029, .032, 0), (36, 20, 30, .025, .018, 2))], [tra, tra2, tra3], "head", True)
    def ponta(nome, az, el, comp, larg, sem, cores, vento=1.):
        p_, d_ = couro_cab(az, el, .034); NL_, NC_ = 11, 4; G = [[p_ + V((x - .4) * larg * (1 + .25 * q), .010 + .10 * min(1, q * 2.2) + .06 * q, -comp * q) for x in np.linspace(0, 1, NC_)] for q in np.linspace(0, 1, NL_)]; pano(nome, G, "head", lambda p: {"head": 1.}, [1, .35, .06, .015, .006, 0, 0, 0, 0, 0, 0], folga=.018, vento=vento, bate=("tronco", "bracos"), peso=1.0, dobra=.10, dentro=.3, inercia=.32)
        u_ = np.linspace(0, NC_ - 1, 25); g = np.random.default_rng(sem); f_ = 1 - np.interp(u_, np.linspace(0, NC_ - 1, 7), g.uniform(0, .20, 7)); veste(nome, nome, np.tile(u_, (44, 1)), np.linspace(0, 1, 44)[:, None] * f_ * (NL_ - 1), .009, cores, 0, 1, 1, pinta_=lambda u, q: 1 if int(q * 1.3 + u * .4) % 4 == 3 else 0); return p_
    for i, a in enumerate((("ponta_a", -152, 8, .74, .062, 4, [tra, tra2, tra]), ("ponta_b", 165, 20, .50, .046, 9, [tra3, tra2, tra]))): peca("no_%d" % i, [(*bola(ponta(*a), (.026, .022, .030), 10, 7), 0)], tra2, "head", True)
    # ------------------------------------------------------------ o peito nu, magro, com faixas cruzadas e o que sobrou do pano no pescoço
    def tira_(nome, pares, e, r, m): return peca(nome, tubo([tronco(g_, z, e) for g_, z in pares], r, 8, .30, V(0, 0, 1)), m, PT, True)
    LG = np.linspace(-180, 180, 41); H = []
    for i, (z, k, g0, e, w, m) in enumerate(((1.305, .055, 20, .006, .021, tra), (1.262, -.030, 60, .008, .020, tra3), (1.218, .040, -30, .007, .020, tra), (1.176, -.022, 10, .009, .019, tra2), (1.138, .018, 90, .007, .020, tra))): tira_("tira%d" % i, [(g_, z + k * math.cos(math.radians(g_ - g0))) for g_ in LG], e, [w], m)
    tira_("cruza", ((-150, 1.20), (-130, 1.27), (-112, 1.34), (-96, 1.40), (-78, 1.455), (-62, 1.50)), .011, [.020], tra3); tira_("cruza_t", ((62, 1.50), (84, 1.44), (104, 1.37), (126, 1.29), (146, 1.22)), .011, [.020], tra3)
    peca("cachecol", [(*tubo([V(k * .105 * math.cos(f), y + k * .098 * math.sin(f), z + .034 * math.sin(f)) for f in np.linspace(0, 2 * math.pi, 33)], [.022, .027, .020, .026], 8, .8), i) for i, (k, z, y) in enumerate(((1.12, 1.540, -.030), (1.00, 1.566, -.032)))], [tra2, tra], {"spine_03": .55, "neck_01": .45}, True)
    for i, x in enumerate((.18, .30, .42, .54, .66, .78)): anel_perna("br%d" % i, "lowerarm_l", x, x + .10, .005 + .003 * (i % 2), [tra3, tra, tra2][i % 3], BC)
    for i, x in enumerate((.52, .66, .80)): anel_perna("bc%d" % i, "upperarm_l", x, x + .11, .005 + .003 * (i % 2), [tra, tra3][i % 2], BC)
    C.tr = so_tronco("Corpo"); fai, fai2 = tra2, cou; troca(FAIXA, (", fai), (1.012", ", fai2), (1.012")); roda(FAIXA)
    # ------------------------------------------------------------ a saia virou tira: cortes fundos, cada pedaço de um comprimento
    troca(SAIA, ("fim = 1 - .05 * np.abs(np.sin(us * 2.7 + sem)) - np.interp(us, np.linspace(0, NC - 1, 23), rg.uniform(0, .045, 23))", "fim = rasga(us, sem)"), ("np.linspace(0, NC - 1, 65)", "np.linspace(0, NC - 1, 129)"), ("(46, 1)", "(60, 1)"), ("np.linspace(0, 1, 46)", "np.linspace(0, 1, 60)"), ("2 if f3(u) - 1.05 < q < f3(u) - .62 else 1 if u < .32 or q > f3(u) - .16 else 0", "1 if q > f3(u) - .30 or (q > 4.2 and int(u * 2.3 + sem) % 4 == 0) else 2 if int(u * 2.3 + sem) % 4 == 2 else 0"), ("[are, are2, oc]", "[tra, tra2, tra3]"), ("peso=2.2", "peso=1.6"))
    def rasga(us, sem):
        g = np.random.default_rng(sem); n = 11; c = np.linspace(0, us[-1], n + 1); c[1:-1] += g.uniform(-.16, .16, n - 1); a = g.uniform(.62, .96, n); fd = g.uniform(.34, .60, n + 1); f = np.zeros(len(us))
        for i, u in enumerate(us): k = min(n - 1, max(0, int(np.searchsorted(c, u) - 1))); d = min(abs(u - c[k]) if k else 9, abs(u - c[k + 1]) if k < n - 1 else 9); j = k if abs(u - c[k]) < abs(u - c[k + 1]) else k + 1; f[i] = a[k] - .05 * abs(math.sin(u * 9)) if d > .10 else fd[j] + (a[k] - fd[j]) * d / .10
        return f
    roda(SAIA); cou2 = tra2; gaze = tra3; roda(BOTAS)
    for l in "lr": [anel_perna("cn%d%s" % (i, l), "calf_" + l, x, x + .085, .006, tra if i % 2 else tra2, BC) for i, x in enumerate((.12, .22))]
    # ------------------------------------------------------------ do ombro sobrou a cúpula, verde e com um pedaço faltando
    to = TRECHO[OMBRO_]; i0, i1 = to.index("OMB_ = {"), to.index("rg = np.random.default_rng(4)"); exec(to[:i0] + "OMB_ = {'clavicle_r': .55, 'upperarm_r': .45}")
    falta = lambda a: float(I(a, [-95, -60, -38, -20, 0, 22, 45, 70, 95], [4, 10, 34, 22, 46, 26, 40, 12, 4])); GC = np.array([[c0 + V(.022, 0, -.012) + V(-math.cos(math.radians(a)) * math.cos(math.radians(b)), math.sin(math.radians(a)) * math.cos(math.radians(b)) * 1.02, math.sin(math.radians(b)) * .98) * .108 for a in np.linspace(-95, 95, 41) for b in [84 + (falta(a) - 84) * q]] for q in np.linspace(0, 1, 9)])
    peca("ombro", fora_de(GC, c0, .011, 0, 1, 1), [bro2, vaz], OMB_, True); H = []
    for a, b, w in ((9, 5, .022), (30, 4, .018), (22, 3, .024), (15, 6, .016), (34, 7, .014)): H.append((*bola(c0 + V(.022, 0, -.012) + (GC[b, a] - c0 - V(.022, 0, -.012)) * 1.055, (w, w * .8, w * .8), 8, 6), 0))
    peca("mancha", H, zin, OMB_, True); ata = lambda nome, pares, e, r, m: peca(nome, tubo([tronco(g_, z, e) for g_, z in pares], [r], 6, .45), m, PT, True); ata("correia", ((-138, 1.47), (-124, 1.42), (-108, 1.36), (-90, 1.30), (-70, 1.25), (-48, 1.21), (-22, 1.18), (10, 1.18)), .020, .013, cou)
    # ------------------------------------------------------------ corrente enferrujada e o balde furado: buraco escuro com a beira torta, areia no fundo e um fio que não para de cair
    bro, bro3 = bro2, m_["ferrugem_c"]; roda(CORRENTE); D["volta_c"].data.materials[0] = fg; me = D["elos"].data; me.materials.append(fg2); me.polygons.foreach_set("material_index", [int((f.vertices[0] // 55) % 3 == 1) for f in me.polygons]); H = []
    for a_, z_, w_ in ((math.pi - .5, -.292, .034), (math.pi + .75, -.205, .022), (4.9, -.265, .028)):
        rr = I(-z_, [.12, .335], [.112, .094]) + .006; ce = B0 + V(rr * math.cos(a_), rr * math.sin(a_), z_); o = V(math.cos(a_), math.sin(a_), 0); s_ = V(-math.sin(a_), math.cos(a_), 0); g = np.random.default_rng(int(a_ * 10)); H.append((*bola(ce, (w_ * .86, .007, w_), 9, 6, (s_, o, Z_)), 0)); H.append((*tubo([ce + s_ * math.cos(f) * w_ * r + Z_ * math.sin(f) * w_ * r * 1.1 + o * .003 for f, r in zip(np.linspace(0, 2 * math.pi, 12), [*g.uniform(.85, 1.25, 11), 1.])], [.0060], 5), 1))
        if w_ == .034: SAI = ce + o * .008 - Z_ * w_ * .5
    peca("furos", H, [vaz, bro3], "balde"); peca("areia_b", [(*bola(B0 + V(0, 0, BC_ - .012), (.100, .100, .022), 14, 7), 0)], po, "balde", True); fio_que_cai("escorre", SAI, .30, .030, [po], .9, .75)
    aco, fio_ = m_["ferrugem"], mat("lamina", (.60, .60, .62)); roda(LAMINA)
