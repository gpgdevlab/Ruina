"""As skins da CAMBARA com modelo próprio. Corpo, poses e ossos das pétalas são os do cambara.py, que é lido em trechos (cada "# ------" dele é um): o golpe acerta igual.
uso: python cambara_skins.py <noite|chapa> <sael_sentinela.blend> <saida.blend>"""
import sys, re, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
SK, _e, _s = sys.argv[1:4]; sys.argv = ["cambara.py", _e, _s]
TRECHO = re.split(r"(?m)^(?=# -{20,})", open(A + "/cambara.py").read().replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", "pass"))
CORPO, ELMO, COLETE, PETALAS = range(4)
def troca(k, *pares):
    for a, b in pares: assert a in TRECHO[k], (k, a); TRECHO[k] = TRECHO[k].replace(a, b)
def corta(k, de, ate=None): t_ = TRECHO[k]; i = t_.index(de); j = t_.index(ate, i) if ate else len(t_); TRECHO[k] = t_[:i] + t_[j:]
def roda(k): exec(compile(TRECHO[k], "cambara[%d]" % k, "exec"), globals())
def asas(desenha, mats, miolo):
    """refaz as cinco pétalas em cima dos mesmos ossos. desenha(i, pt, L, w) -> partes; pt(u, x, z): u ao longo (0 a 1), x de lado e z para a câmera (metros)"""
    i = TRECHO[PETALAS].index("for i, (an, L, w, lz, c_) in enumerate(PET):\n    o, d = np.array(INFO"); j = TRECHO[PETALAS].index("osso_arma(np.array(INFO[4]"); fim = TRECHO[PETALAS][j:]; exec(compile(TRECHO[PETALAS][:i], "petalas", "exec"), globals())
    for i, (an, L, w, lz, c_) in enumerate(PET):
        o, d = np.array(INFO[i]["o"]), np.array(INFO[i]["d"]); n = -l_; s = np.cross(n, d)
        def peso(p, o=o, d=d, L=L, i=i):
            x = min(NS - 1e-6, max(0., float((np.asarray(p) - o) @ d) / L * NS)); w_ = {}
            for k in range(NS): w_["petala%d_%d" % (i, k + 1)] = max(0., 1 - abs(x - k - .5)) if .5 < x < NS - .5 else float(k == (0 if x <= .5 else NS - 1))
            return {b: v for b, v in w_.items() if v > 1e-4}
        peca("petala%d" % i, desenha(i, lambda u, x, z=0., o=o, d=d, L=L, s=s, n=n: o + d * L * u + s * x + n * z, L, w), mats, peso, True)
    miolo(); exec(compile(fim, "fim", "exec"), globals())
smin = lambda x: max(0., math.sin(x))
if SK == "noite":
    # ------------------------------------------------------------ flor que só abre no escuro: quinze pétalas finas, com luz na ponta
    roda(CORPO); noi = mat("noite", (.16, .26, .46)); noe = mat("noite_e", (.10, .16, .32)); lua = mat("lua", (.55, .62, .82)); lum = mat("lume", (.55, .95, .78), 1.)
    pinta("Corpo", [noe, noi, bre], lambda c, d: 1 if d[:4] in MAO else 2 if d[:4] in ("foot", "ball") else 0)
    for o in D:
        if o.name.startswith(("bota", "biq")): o.data.materials[0] = noe
    corta(ELMO, "peca(\"elmo\""); roda(ELMO)
    peca("elmo", fora_de(np.array([[cz(az, el, .028 + .012 * math.sin(math.radians(el * 1.6)) ** 2) for az in range(-180, 181, 9)] for el in (90, 76, 62, 48, 34, 20, 6, -8, -22, -34)]), CR, .012), noe, "head", True)
    H = []      # o elmo é uma flor que ainda não abriu: seis sépalas claras com fenda escura no meio, e a ponta torcida para trás
    for k, az0 in enumerate((-32, 32, -92, 92, -150, 150)):
        L_ = np.array([cz(az0 + np.sign(az0) * 16 * u, e0, .040 + .010 * math.sin(math.pi * u)) for u, e0 in zip(np.linspace(0, 1, 9), np.linspace(12 if abs(az0) < 40 else -30, 86, 9))]); T_ = np.gradient(L_, axis=0); W_ = [.020, .036, .048, .054, .054, .048, .038, .026, .012]
        for p, t__, w_ in [(L_, T_, W_)]: H += [(*x[:2], 0) for x in fora_de(np.array([[q_ + un(np.cross(g_, un(q_ - CR))) * a * x + un(q_ - CR) * .012 * (1 - x * x) for x in (-1, -.5, 0, .5, 1)] for q_, g_, a in zip(p, t__, w_)]), CR, .010)]
    tp = cubica(CR + V(0, .02, .10), CR + V(0, .05, .17), CR + V(0, .10, .22), CR + V(0, .16, .225), 10); H += [(*tubo(tp, [.082, .070, .052, .034, .018, .006], 9), 0), (*bola(tp[-1], (.014, .014, .014), 7, 5), 2)]
    for a in (0, 2.1, 4.2): H.append((*tubo([p + V(math.cos(a + 3 * u), math.sin(a + 3 * u) * .7, math.sin(a + 3 * u) * .7) * w_ for p, u, w_ in zip(tp, np.linspace(0, 1, 10), np.interp(np.linspace(0, 1, 10), [0, .2, .4, .6, .8, 1], [.082, .070, .052, .034, .018, .004]))], [.010, .008, .004], 5), 1))
    peca("botao_e", H, [lua, noe, lum], "head", True)
    peca("viseira", fora_de(np.array([[cz(az, -2 + 13 * (abs(az) / 70) ** 2 * .5 + v * 4.2 * (1 - (abs(az) / 74) ** 3), .046) for az in np.linspace(-70, 70, 25)] for v in (1, 0, -1)]), CR, .008), lum, "head", True)
    troca(COLETE, (".018, cre, apara", ".018, lua, apara"), (".012), ard, {", ".012), noi, {"), (".012), cou, PT, True)", ".012), noe, PT, True)"), ("(.960, 1.040, .026, cou), (.985, 1.012, .038, mos)", "(.960, 1.040, .026, noe), (.990, 1.008, .038, lum)"), ("range(4): anel_perna(\"faixa%d%s\" % (i, l), \"calf_\" + l, .12 + .16 * i, .25 + .16 * i, .012 + .003 * (i % 2), cre)", "range(1): anel_perna(\"faixa%d%s\" % (i, l), \"calf_\" + l, .10, .72, .014, lua)"), ("range(3): anel_perna(\"pulso%d%s\" % (i, l), \"lowerarm_\" + l, .34 + .20 * i, .52 + .20 * i, .012 + .003 * (i % 2), cre)", "range(1): anel_perna(\"pulso%d%s\" % (i, l), \"lowerarm_\" + l, .30, .96, .013, lua)")); roda(COLETE)
    for l in "lr":      # cachecol não: gola de sépalas; e um veio de luz na canela e no antebraço
        for osso, a, b in (("calf_", .14, .66), ("lowerarm_", .36, .90)): peca("veio_" + osso + l, tubo([membro(BC, osso + l, x, x + .001, 40 + 30 * math.sin(6 * x), 41 + 30 * math.sin(6 * x), .030, 2, 2)[0][0, 0] for x in np.linspace(a, b, 8)], [.004, .008, .004], 5), lum, osso + l, True)
    H = []
    for k in range(9):
        f2 = math.radians(-90 + 40 * k); o_ = V(math.cos(f2), math.sin(f2), 0); p = V(0, -.022, 1.400) + o_ * .085; lt = np.cross(Z_, o_); d_ = un(o_ * 1.1 + Z_ * .30); H += [(*x[:2], k % 2) for x in fora_de(np.array([[p + d_ * .115 * u - Z_ * .05 * u * u + lt * x * .036 * math.sin(math.pi * (.15 + .85 * u)) for x in (-1, 0, 1)] for u in np.linspace(0, 1, 5)]), V(0, -.02, 1.36), .008)]
    peca("gola_s", H, [lua, noi], {"spine_03": .8, "neck_01": .2}, True)
    def fina(i, pt, L, w):
        q = []
        for k, (ab, co, wd) in enumerate(((0, 1.0, .50), (.66, .84, .44), (-.66, .86, .44))):      # três pétalas de ponta fina por asa: a do meio na frente
            eixo = lambda u, ab=ab, co=co: (co * u * .99, w * ab * 1.05 * u ** .8); lg = lambda u, wd=wd: w * wd * smin(math.pi * min(1, .04 + .96 * u) ** 1.15) ** .8 + .001; z0 = .030 - .016 * (k > 0) - .006 * k; cv = lambda u, w=w: .16 * w * u ** 3
            G = np.array([[pt(eixo(u)[0], eixo(u)[1] + x * lg(u), z0 + .026 * (1 - x * x) + cv(u)) for x in np.linspace(-1, 1, 9)] for u in np.linspace(0, 1, 20)]); q += [(*x[:2], m_) for x, m_ in zip(placa(G, .010), ((3, 0, 1), (0, 0, 1), (0, 0, 1))[k])]
            for x in (-1, 1): q.append((*tubo([pt(eixo(u)[0], eixo(u)[1] + x * lg(u), z0 + cv(u)) for u in np.linspace(.62, 1, 8)], [.002, .006, .0085, .007], 5), 2))      # a luz corre só na beirada da ponta
            q.append((*tubo([pt(*eixo(u), z0 + .026 + cv(u)) for u in np.linspace(.05, .92, 10)], [.009, .007, .003], 5), 1))
        for k in range(4): a = (k - 1.5) * .34; q += [(*tubo([pt(.1, 0, .03), pt(.36, a * w * .7, .055), pt(.56 + .03 * (k % 2), a * w, .050)], [.005, .004], 5), 0), (*bola(pt(.57 + .03 * (k % 2), a * w, .050), (.013, .013, .013), 7, 5), 2)]      # estames
        return q
    asas(fina, [noi, noe, lum, lua], lambda: peca("miolo", [(*bola(B0 - f_ * .005, (.085, .060, .085), 12, 8), 0), (*bola(B0 - f_ * .045, (.045, .035, .045), 9, 6), 1)], [noe, lum], "spine_03", True))
else:
    # ------------------------------------------------------------ Karvan não tem flor: alguém fez uma, de chapa de casco, rebite e dobradiça
    roda(CORPO); cha = mat("chapa", (.60, .63, .68)); che = mat("chapa_e", (.38, .40, .46)); fer = mat("ferrugem", (.70, .36, .16)); bra = mat("brasa", (1., .62, .22), 1.); cro = mat("cromo", (.90, .92, .95)); lok = mat("lona_k", (.36, .38, .39))
    pinta("Corpo", [lok, cou, cou], lambda c, d: 1 if d[:4] in MAO else 2 if d[:4] in ("foot", "ball") else 0); corta(ELMO, "peca(\"elmo\""); roda(ELMO)
    peca("touca", fora_de(np.array([[cz(az, el, .020 if abs(az) > 75 else .003) for az in range(-180, 181, 9)] for el in (90, 76, 62, 48, 34, 20, 6, -8, -22, -34)]), CR, .012), cou, "head", True)
    AZ = (-96, -62, -30, 0, 30, 62, 96); mz = lambda az, z, e: V(math.sin(math.radians(az)) * (.098 + e), -.045 - math.cos(math.radians(az)) * (.118 + e), z)      # máscara de solda: sete faces retas, testa alta, queixo em bico
    peca("mascara", fora_de(np.array([[mz(az, z + dz * math.cos(math.radians(az)), e) for az in AZ] for z, e, dz in ((1.700, -.022, .020), (1.660, .010, .006), (1.560, .034, 0), (1.490, .026, -.010), (1.462, .004, -.020))]), CR, .014), cha, "head")
    peca("visor", fora_de(np.array([[mz(az, z, e) for az in (-52, -30, 0, 30, 52)] for z, e in ((1.618, .034), (1.566, .047))]), CR, .012), bre, "head"); peca("visor_l", fora_de(np.array([[mz(az, z, .056) for az in (-44, -30, 0, 30, 44)] for z in (1.601, 1.585)]), CR, .006), bra, "head")
    peca("parafuso", [(*torno(mz(s * 96, 1.605, -.010), V(s, 0, 0), [(0, .030), (.024, .030), (.030, .018)], 8), 0) for s in (-1, 1)] + [(*bola(mz(s * 20, 1.512 - .020 * k, .044), (.007, .007, .007), 6, 4), 1) for s in (-1, 1) for k in range(2)], [fer, che], "head", True)
    peca("crista", [(*caixa(cz(180, 60 - 26 * k, .040) + V(0, .02, 0), (X_, un(V(0, .5, 1)), un(V(0, 1, -.5))), (.012, .030, .058 - .010 * k)), 0) for k in range(3)], fer, "head")
    troca(COLETE, (".018, cre, apara", ".018, cou, apara"), (".012), ard, {", ".012), lok, {"), (".012), cou, PT, True)", ".012), che, PT, True)"), ("(.960, 1.040, .026, cou), (.985, 1.012, .038, mos)", "(.950, 1.045, .028, che), (.985, 1.012, .040, fer)"), (".003 * (i % 2), cre)\n    for i in range(3)", ".003 * (i % 2), lok)\n    for i in range(3)"), (".003 * (i % 2), cre)", ".003 * (i % 2), cou)")); roda(COLETE)
    B2 = bvh("Corpo", "botal", "botar")
    for l in "lr":      # ombreira, joelheira e caneleira de chapa dobrada
        placa_membro("ombro" + l, "upperarm_" + l, -.10, .42, -50, 200, .036, cha, liso=False, esp=.012, perfil=[.5, 1, 1.2, 1.2, 1.1, 1.0]); placa_membro("ombro_b" + l, "upperarm_" + l, .36, .60, -40, 190, .024, che, liso=False, esp=.010, perfil=[1.1, 1.1, 1, 1, 1, .9]); placa_membro("canela" + l, "calf_" + l, .06, .80, -62, 62, .026, cha, B2, liso=False, esp=.012); placa_membro("joelho" + l, "thigh_" + l, .84, 1.06, -56, 56, .030, che, liso=False, esp=.012)
        G, c_ = membro(BC, "lowerarm_" + l, .46, 1.0, -180, 180, .020, 13, 4, perfil=[1.5, 1, .9, .9]); peca("luva" + l, fora_de(G, c_, .010), cou, "lowerarm_" + l)
    def lamina(i, pt, L, w):
        """duas chapas cortadas à mão, a comprida por cima da curta, soldadas no comprimento. A ponta sai quebrada, nunca um bico no meio"""
        q = []; g = 1 if i % 2 else -1; z1 = pt(0, 0, 1) - pt(0, 0); N = np.linspace(0, 1, 13)
        def chapa_(U, D_, F_, z, cor_, e_):      # U: posição ao longo; D_, F_: beirada de dentro e de fora
            G = np.array([[pt(I(n, np.linspace(0, 1, len(U)), U), g * w * (I(n, np.linspace(0, 1, len(U)), D_) * (1 - v) + I(n, np.linspace(0, 1, len(U)), F_) * v), z - .046 * v * v + .012 * n) for v in (0, .33, .67, 1)] for n in N])
            q.extend((*x[:2], m) for x, m in zip(placa(G if g > 0 else G[:, ::-1], .013), (cor_, 1, e_))); return G
        chapa_([.0, .10, .38, .62, .80], [.06, .10, .10, .02, -.40], [-.24, -.76, -1.16, -1.02, -.50], .020, 1, 1); A_ = chapa_([.0, .12, .42, .76, 1.0], [-.08, -.16, -.24, -.14, .16], [.24, .70, 1.10, .84, .22], .048, 0, 0)
        q.append((*tubo(A_[:, 0] + z1 * .004, [.0115], 5), 2)); q.append((*tubo(A_[9:, -1], [.004, .010, .006], 5), 2))      # o cordão de solda, e a ponta queimada de maçarico
        for u, x in ((.26, .16), (.46, .14), (.66, .16), (.30, -.42), (.50, -.44)): q.append((*bola(pt(u, g * w * x, .060 if x > 0 else .024), (.0145, .0145, .012), 6, 5), 3))
        q.append((*tubo([pt(0, 0, .030), pt(.22, 0, .066)], [.026, .018], 6), 1)); return q
    asas(lamina, [cha, che, fer, cro], lambda: peca("miolo", [(*torno(B0 - l_ * .12, l_, [(0, .055), (.03, .070), (.21, .070), (.24, .055)], 10), 0), (*torno(B0 - f_ * .02, -f_, [(0, .050), (.05, .046), (.055, .02)], 10), 1), (*bola(B0 - f_ * .072, (.026, .014, .026), 8, 5), 2)], [che, fer, bra], "spine_03"))
print("SKIN OK", SK)
