"""As skins da TILDE com modelo próprio. Corpo, poses e mãos são os do tilde.py, que é lido em trechos (cada "# ------" dele é um): o golpe acerta igual.
uso: python tilde_skins.py <neon|jovem> <sael_sentinela.blend> <saida.blend>"""
import sys, re, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
SK, _e, _s = sys.argv[1:4]; sys.argv = ["tilde.py", _e, _s]
TRECHO = re.split(r"(?m)^(?=# -{20,})", open(A + "/tilde.py").read().replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", "pass"))
CORPO, TUNICA, CALCA, SAIA, COQUE, TINTA = range(6)
def troca(k, *pares):
    for a, b in pares: assert a in TRECHO[k], (k, a); TRECHO[k] = TRECHO[k].replace(a, b)
def corta(k, de, ate=None):
    t_ = TRECHO[k]; i = t_.index(de); j = t_.index(ate, i) if ate else len(t_); TRECHO[k] = t_[:i] + t_[j:]
def roda(k): exec(compile(TRECHO[k], "tilde[%d]" % k, "exec"), globals())
def recolore(nome, mats, fn):
    """pinta uma peça pronta: fn(centro da face) -> índice do material"""
    me = D[nome].data; me.materials.clear(); [me.materials.append(x) for x in mats]; P = np.array([v.co for v in me.vertices]); me.polygons.foreach_set("material_index", [fn(P[list(f.vertices)].mean(0)) for f in me.polygons]); me.update()
if SK == "jovem": corta(CORPO, "P_ = pts", "rosto(mat("); troca(CORPO, ("lat); R = C.R", "lat); C.R = R = C.R"), ("mat(\"sobrancelha\", (.80, .80, .85))", "esc")); corta(CORPO, "for s in (1, -1): peca(\"vinco")
roda(CORPO)
if SK == "neon":
    # ------------------------------------------------------------ em Karvan não se pinta placa: entorta-se tubo de vidro e enche-se de luz
    bor = mat("borracha", (.10, .10, .17)); bo2 = mat("borracha_c", (.30, .29, .44)); nm = mat("neon_m", (1., .35, .62), 1.); nc = mat("neon_c", (.35, .88, .98), 1.)
    pinta("Corpo", [pel, bor, bor], lambda c, d: 0 if d in ("head", "neck_01") or d[:4] in MAO or d[:5] in ("upper", "lower") else 1)
    for o in D:
        if o.name.startswith(("bota", "biq")): o.data.materials[0] = bo2
    aca, cre_, cre = bor, cre, bo2; corta(TUNICA, 'peca("trespasse"', 'peca("gola"'); troca(TUNICA, ("1.410 + .032 * v", "1.405 + .078 * v"), (".080, .077", ".080 + .020 * v, .077 + .020 * v")); roda(TUNICA); linha = lambda nome, L, r, m, e: peca(nome, tubo([tronco(g_, z, e) for g_, z in L], [r], 6), m, PT, True)
    linha("fecho", [(-92 + (z - 1.05) * 95, z) for z in np.linspace(1.39, 1.07, 10)], .0100, nc, .016); linha("ombro_n", [(g_, 1.335 + .02 * math.sin(math.radians(g_))) for g_ in np.linspace(150, 390, 25)], .0095, nm, .016)
    for l, s in (("l", 1), ("r", -1)):      # ombreira de borracha, em duas telhas
        for i, (s0, s1, e) in enumerate(((.06, .30, .032), (.22, .46, .022))): G, c_ = membro(BC, "upperarm_" + l, s0, s1, -25, 205, e, 15, 5, perfil=[.5, .9, 1.1, 1.1, .9]); peca("telha%d%s" % (i, l), fora_de(G, c_, .010), bor if i else bo2, "upperarm_" + l, True)
        G, c_ = membro(BC, "lowerarm_" + l, .52, 1.0, -180, 180, .016, 21, 5, perfil=[1.5, 1, .8, .8, 1.]); peca("luva" + l, fora_de(G, c_, .008), bo2, "lowerarm_" + l, True)
    p_, lx, _, ox = base_local(90, 1.20, .050); peca("bateria", [(*caixa(p_, (lx, ox, Z_), (.088, .040, .095)), 0)] + [(*tubo([p_ + ox * .044 + lx * x - Z_ * .06, p_ + ox * .044 + lx * x + Z_ * .06], [.0100], 6), 1) for x in (-.045, 0, .045)], [bo2, nm], {"spine_02": .5, "spine_03": .5})
    ard_, ard = ard, bor; roda(CALCA)
    for l in "lr": D["barra" + l].data.materials[0] = nm
    troca(SAIA, ("[aca, cre, tin, ace], 0, 3, 1", "[bor, nc, nm, bo2], 0, 3, 1"), ("    if v > .945: return 1\n", "    if .90 < v < .945: return 1\n    if v > .945: return 0\n    if x < .035 or x > .965: return 3\n"), ("    return 2 if .04 < x < .93 and abs(v - meio) < larg and not (x < .34 and int(v * 90) % 4 == 0) else 0", "    return 2 if .06 < x < .94 and (abs(v - (.52 + .10 * math.sin(x * 14))) < .022 or abs(v - (.66 + .10 * math.sin(x * 14))) < .022) else 0")); roda(SAIA)
    corta(COQUE, 'peca("pincel"', "H = []\nfor az"); roda(COQUE); az_ = un(np.cross(bx, X_)); fio_ = lambda k: tubo([pq(.10 + .125 * u) + az_ * k * .036 * math.sin(math.pi * min(1, u * 1.02) ** .62) for u in np.linspace(0, 1, 12)], [.0078], 6)
    peca("pincel", [(*tubo([pq(-.18), pq(.10)], [.0085], 6), 0), (*fio_(1), 1), (*fio_(-1), 1), (*tubo([pq(.085), pq(.108)], [.0150], 7), 2)], [nm, nc, bo2], "head", True)      # o pincel virou letreiro: só o contorno, aceso
    # óculos de solda, com a lente acesa
    raio = lambda g_, e: V(0, -.045, 0) + V(math.sin(math.radians(g_)) * (.0745 + e), -math.cos(math.radians(g_)) * (rn + e), 0); rn = np.linalg.norm((R.cola(0, 1.577, 0) - V(0, -.045, 0))[:2]) + .004
    peca("lente", fora_de(np.array([[raio(g_, .012) + Z_ * (1.573 + v * .0215 * (1 - (abs(g_) / 74) ** 5)) for g_ in np.linspace(-72, 72, 21)] for v in (1, 0, -1)]), V(0, -.045, 1.57), .006), nc, "head", True)
    peca("aro", [tubo([raio(g_, .012) + Z_ * (1.573 + v * .0235) for g_ in np.linspace(-92, 92, 27)], [.0058], 5) for v in (1, -1)], bor, "head", True)
    corta(TINTA, "for l in \"lr\":", "peca(\"rosto_t\""); corta(TINTA, "peca(\"rosto_t\"", "M.cfg.update")      # no lugar da tinta, tubo de luz colado no braço
    for l in "lr":
        for i, (osso, s0, s1, g0, on, m) in enumerate((("upperarm_", .44, .92, 90, 50, nm), ("lowerarm_", .06, .50, 90, -60, nc), ("lowerarm_", .06, .50, -90, 60, nc))):
            L = [membro(BC, osso + l, s0 + (s1 - s0) * x, s0 + (s1 - s0) * x + .001, g0 + on * math.sin(x * 6.2), g0 + on * math.sin(x * 6.2) + 1, .011, 2, 2)[0][0, 0] for x in np.linspace(0, 1, 15)]; peca("tubo%d%s" % (i, l), tubo(L, [.0085], 6), m, osso + l, True)
    roda(TINTA)
else:
    # ------------------------------------------------------------ cinquenta anos antes: aprendiz da feira, com a tinta só nos dedos e a ponta da trança servindo de pincel
    cas = mat("cabelo_s", (.20, .13, .15)); ver = mat("verde", (.18, .40, .40)); cor = mat("coral", (.78, .34, .27)); D["sobrancelha_l"].data.materials[0] = D["sobrancelha_r"].data.materials[0] = cas
    pinta("Corpo", [pel, ver, cre, tin], lambda c, d: 3 if d[:4] in MAO and d[:4] != "hand" else 2 if d[:5] == "upper" and (c - h(d)) @ un(t(d) - h(d)) < .62 * np.linalg.norm(t(d) - h(d)) else 0 if d in ("head", "neck_01") or d[:4] in MAO or d[:5] in ("upper", "lower") else 2 if c[2] > 1.04 else 1)
    corta(TUNICA, 'peca("trespasse"'); troca(TUNICA, ("(np.abs(P[:, 0]) < .158), .018, aca", "(np.abs(P[:, 0]) < .158), .016, cre")); roda(TUNICA); corpo_ = C.corpo
    for l in "lr":      # manga dobrada no meio do braço
        G, c_ = membro(BC, "upperarm_" + l, .16, .66, -180, 180, .026, 25, 6, perfil=[.3, .9, 1.3, 1.4, 1.3, 1.2]); peca("manga" + l, fora_de(G, c_, .008), cre, PT, True); G, c_ = membro(BC, "upperarm_" + l, .56, .72, -180, 180, .040, 25, 4, perfil=[.6, 1., 1., .5]); peca("dobra" + l, fora_de(G, c_, .010), aca, "upperarm_" + l, True)
    # colete curto, aberto na frente, e lenço no pescoço
    casca("colete", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]) & (P[:, 2] > 1.165) & (P[:, 2] < 1.405) & (np.abs(P[:, 0]) < .150) & ((np.abs(P[:, 0]) > .050 + .10 * np.maximum(0, 1.26 - P[:, 2])) | (P[:, 1] > -.03)), .031, aca, apara=14)      # mesma malha da camisa, só mais para fora: uma nunca atravessa a outra
    A_ = np.linspace(-90, 270, 49); LG = np.array([[elipse(a, 1.402 + .046 * v + .014 * math.sin(math.radians(a)) + .004 * math.sin(math.radians(a * 5) + v * 2), .078 + .022 * math.sin(math.pi * v) ** .7 + .0045 * math.sin(math.radians(a * 9) + v * 5), .075 + .022 * math.sin(math.pi * v) ** .7 + .0045 * math.sin(math.radians(a * 9) + v * 5), -.022) for a in A_] for v in np.linspace(1, 0, 6)])
    peca("lenco", [(*x[:2], 0) for x in fora_de(LG, V(0, -.022, 1.42), .008)] + [(*caixa(V(-.020, -.128, 1.402), (X_, Y_, Z_), (.017, .013, .016)), 0)] + [(*x[:2], 0) for k, dz in ((-1, .078), (.55, .060)) for x in fora_de(np.array([[V(-.020 + k * .030 * q + w * .016 * (.5 + q), -.136 - .006 * q, 1.396 - dz * q - (.012 if w and q == 1 else 0) * w * k) for w in (-1, 0, 1)] for q in (0, .5, 1)]), V(0, 0, 1.36), .006)], cor, {"spine_03": .6, "neck_01": .4}, True)
    ard = ver; troca(CALCA, ("N = 27", "N = 61"), (".02, .98, 9", ".02, .98, 26"), (".10, .66, 7", ".08, .50, 12"), (".63, .76, .015, cre", ".46, .60, .020, cre"), ("i, (z0, z1, e, m) in enumerate(((.975, 1.075, .026, ard), (1.008, 1.034, .038, cre)))", "i, (z0, z1, e, m) in enumerate(((.985, 1.075, .028, cor), (1.012, 1.030, .040, aca)))")); roda(CALCA); g = np.random.default_rng(8)
    for l in "lr":      # pingos de toda cor que ela já usou
        X = [(h("thigh_" + l) + (t("calf_" + l) - h("thigh_" + l)) * g.uniform(.18, .66) + V(g.uniform(-.13, .13), g.uniform(-.13, .13), 0), g.uniform(.011, .021), k % 4 + 1) for k in range(30)]; recolore("calca" + l, [ver, aca, cor, cre, tin], lambda p: next((k for q, r, k in X if np.linalg.norm((p - q) * [.8, .8, 1]) < r * (1.5 + .45 * math.sin(11 * math.atan2(p[2] - q[2], p[1] - q[1]) * .45 + k * 2))), 0))
    # saia curta de pano amarrado na cintura, só de um quadril ao outro por trás; e dois potes de tinta na faixa
    troca(SAIA, ("NC, NL, comp, r0 = 15, 10, .60, .024", "NC, NL, comp, r0 = 15, 10, .33, .022"), ("[aca, cre, tin, ace], 0, 3, 1", "[aca, cre, cor, ace], 0, 3, 1"), ("np.linspace(-14, 240, NC)", "np.linspace(0, 222, NC)"), ("    if v > .945: return 1\n", "    if v > .90: return 1\n"), ("    return 2 if .04 < x < .93 and abs(v - meio) < larg and not (x < .34 and int(v * 90) % 4 == 0) else 0", "    return 2 if .70 < v < .78 else 0")); roda(SAIA)
    H = []
    for i, (g_, k) in enumerate(((132, 3), (164, 2))): p, lx, _, ox = base_local(g_, 1.000, .062); H += [(*tubo([p + Z_ * .034, p - Z_ * .040], [.030, .034], 9), 0), (*tubo([p + Z_ * .034, p + Z_ * .046], [.031, .031], 9), k)]
    peca("potes", H, [cre, aca, cor, tin], CIN)
    cab = cas; touca(cab, .010); RZ = (180, 14); penteado(cab, RZ, [-164, -150, -136, -122, -109, -97, -86, -75, -65, -55, -46, -37, -28, -19, -10, -2, 7, 16, 25, 34, 44, 54, 65, 77, 90, 104, 119, 135, 152, 170], r=(.007, .0135, .013, .010), alto=.006, e=.012)
    H = []
    for az, el, fx, fz, r in ((-40, 34, -.045, -.085, .0125), (-18, 36, -.040, -.060, .0110), (12, 36, .040, -.065, .0115), (42, 32, .036, -.090, .0120), (-66, 18, -.012, -.115, .0100)): p, dd = cranio(az, el, .010); b = p + V(fx, -.004, fz); H.append((cubica(p - dd * .006, p + dd * .026, b + dd * .020 + V(0, 0, .035), b, 9), [r * .7, r, r * .8, .002], 6, .6, None))
    fios("franja", H, cab, linhas=5, prende=(1, .40, .18, .12, .08), bola_=(CR + V(0, -.012, -.010), .090), vento=.35)
    # trança grossa até a cintura; o último palmo vive molhado de tinta
    p0, d = cranio(*RZ, .012); Q = cubica(p0 - d * .012, p0 + d * .075 + V(0, 0, .020), p0 + d * .080 + V(-.03, 0, -.24), p0 + d * .050 + V(-.05, .02, -.58), 60); VV, FF, uu, mm = [], [], [], []; T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); L_ = un(np.cross(T[20], X_)); s_ = np.linspace(0, 1, 60)
    for k in range(3):
        f = s_ * 30 + k * 2 * math.pi / 3; z_ = np.stack([np.cross(L_, x) for x in T]); P = Q + z_ * (np.sin(f) * .021 * (1 - .25 * s_))[:, None] + L_ * (np.sin(2 * f) * .012)[:, None]; r = np.where(s_ < .84, .0185, .0185 * np.maximum(.1, (1 - s_) / .16) ** .6 * 1.25); X_v, F = tubo(P[:], r, 7); n = len(VV); VV += list(X_v); FF += [tuple(a + n for a in q) for q in F]; uu += list(np.repeat(s_, 7)); mm += [1 if np.mean([s_[a // 7] for a in q]) > .80 else 0 for q in F]
    fios("tranca", [dict(p=Q, V=VV, F=FF, u=uu, m=mm)], [cab, tin], linhas=9, prende=(1, .55, .14, .045, .020, .012, .008, .006, .005), bola_=CRANIO, vento=.5, peso=1.4); peca("no_t", bola(p0 + d * .016, (.034, .030, .034), 10, 7), cor, "head", True)
    corta(TINTA, "for l in \"lr\":", "peca(\"rosto_t\""); troca(TINTA, ("R.cola(-46 + v * 17, 1.541 + v * .028 + u * .0095", "R.cola(-50 + v * 9, 1.536 + v * .006 + u * .0110"))
    for l in "lr":      # as primeiras manchas: subiram da mão até o pulso, em dedos de tinta
        for i, (g_, s_1) in enumerate(((-150, .62), (-90, .50), (-30, .66), (30, .48), (90, .58), (150, .52))): G, c_ = membro(BC, "lowerarm_" + l, s_1, 1.02, g_ - 34, g_ + 34, .0045, 7, 7); w = np.array([.10, .45, .70, .85, .95, 1, 1])[:, None, None]; m_ = G.mean(1, keepdims=True); peca("mancha%d%s" % (i, l), fora_de(m_ + (G - m_) * w, c_, .004), tin, "lowerarm_" + l, True)
        G, c_ = membro(BC, "hand_" + l, .0, .95, -180, 180, .0035, 21, 5); peca("mao_t" + l, fora_de(G, c_, .003), tin, "hand_" + l, True)
    roda(TINTA)
if "sai" in globals(): print("SKIN OK", SK)
