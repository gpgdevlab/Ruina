"""As skins do ASTER com modelo próprio. Corpo, pegada e lâminas são os do aster.py, que é lido em trechos (cada "# ------" dele é um): o golpe acerta igual.
uso: python aster_skins.py <papel|ceu> <kobar.blend> <saida.blend>"""
import sys, re, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
SK, _e, _s = sys.argv[1:4]; sys.argv = ["aster.py", _e, _s]
TRECHO = re.split(r"(?m)^(?=# -{20,})", open(A + "/aster.py").read().replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", "pass"))
CORPO, MASCARA, ANEIS, TUNICA, CALCA, ABA, LUAS = range(7)
def troca(k, *pares):
    for a, b in pares: assert a in TRECHO[k], (k, a); TRECHO[k] = TRECHO[k].replace(a, b)
def corta(k, de, ate=None):
    t = TRECHO[k]; i = t.index(de); j = t.index(ate, i) if ate else len(t); TRECHO[k] = t[:i] + t[j:]
def roda(k): exec(compile(TRECHO[k], "aster[%d]" % k, "exec"), globals())
roda(CORPO)
CORES = dict(papel=(.90, .84, .70), papel_e=(.62, .54, .46), papel_c=(.97, .94, .85), risco=(.16, .34, .42), noite=(.10, .10, .30), noite_e=(.05, .05, .16), noite_c=(.30, .28, .60))
m_ = {k: mat(k, c) for k, c in CORES.items()}; estr = mat("estrela", (.9, .95, 1.), 1.)
def linha(nome, pares, r, m, e=.014): return peca(nome, tubo([tronco(g_, z, e) for g_, z in pares], [r], 5, .5), m, PT, True)
if SK == "papel":
    # ------------------------------------------------------------ gente feita de mapa dobrado: máscara de poucas faces, com o vinco no meio
    pap, pap2, pap3, ris = (m_[k] for k in ("papel", "papel_e", "papel_c", "risco")); pinta("Corpo", [pap, pap3, pap, pap2], cor_corpo); car, mae, luz_ = pap3, pap2, luz; D["cabeca"].data.materials[0] = pap
    corta(MASCARA, 'peca("mascara"', "for s, n in"); corta(MASCARA, 'peca("rumo"'); roda(MASCARA)
    AF, VF = (-80, -44, 0, 44, 80), (0, .22, .52, .76, 1.); EF = np.array([[.002, .012, .020, .012, .002], [.004, .002, .030, .002, .004], [.004, .016, .018, .016, .004], [.002, .004, .036, .004, .002], [.0, .004, .012, .004, .0]])
    peca("mascara", fora_de(np.array([[cara(a, v, EF[j, i]) for i, a in enumerate(AF)] for j, v in enumerate(VF)]), CC, .012, 0, 1, 1), [pap3, pap2], "head")
    for n in ("fenda_r", "fenda_l", "olho_r", "olho_l"):
        for v in D[n].data.vertices: v.co.y -= .016
    peca("rota_m", tubo([cara(a, v, .030) for a, v in ((-60, .10), (-34, .20), (-14, .16), (4, .30), (4, .62), (-16, .78), (-12, .95))], [.0055], 5, .6), cor, "head")
    # o capuz: a folha dá a volta na cabeça em gomos dobrados, um vinco para fora, um para dentro
    AH, EH = np.linspace(46, 314, 9), (88, 60, 25, -8, -38); GH = np.array([[(lambda d: (lambda x: (np.array(x[0]) if x[0] is not None and e > -30 else CC + d * .105) + d * (.010 if i in (0, 8) else .034 if i % 2 else .014))(BH.ray_cast(Vector(CC + d * .4), Vector(-d))))(V(math.sin(math.radians(a)) * math.cos(math.radians(e)), -math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e)))) for i, a in enumerate(AH)] for j, e in enumerate(EH)])
    peca("capuz", fora_de(GH, CC, .010, 0, 1, 1), [pap, pap2], "head"); peca("capuz_f", [tubo(GH[:, i] + (GH[:, i] - CC) * .02, [.0060], 5) for i in (0, 8)] + [tubo(GH[2] + (GH[2] - CC) * .02, [.0055], 5)], ris, "head")
    # a rosa dos ventos dobrada em oito pontas, que gira atrás da cabeça no lugar dos anéis
    c = V(0, -.062, 1.752); eixo = un((-.72, -.70, .06)); cr = c - eixo * .150 + V(0, 0, .020); osso_arma(cr, "head", "anel_a"); osso_arma(cr, "head", "anel_b"); ua = un(np.cross(eixo, Z_)); va = np.cross(eixo, ua); H = []
    for k in range(8):
        a = k * math.pi / 4 + .0; L_ = .355 if k % 2 == 0 else .235; d = ua * math.cos(a) + va * math.sin(a); s_ = -ua * math.sin(a) + va * math.cos(a); p0 = cr; pt = cr + d * L_; b_ = cr + d * .105 + s_ * .064; b2 = cr + d * .105 - s_ * .064; al = eixo * .022
        for q, m in (((p0 + al, b_, pt), 0 if k % 2 == 0 else 2), ((p0 + al, pt, b2), 4 if k % 2 == 0 else 1)): H += [(np.array(q), [(0, 1, 2)], m), (np.array(q) - eixo * .004, [(2, 1, 0)], m)]
    H.append((*bola(cr + eixo * .03, (.026,) * 3, 8, 6), 3)); peca("rosa", H, [pap3, pap2, cor, lat, ris], "anel_a")
    M.cfg["aneis"] = dict(c=cr.tolist(), a=eixo.tolist(), b=eixo.tolist(), gira=eixo.tolist())
    # ------------------------------------------------------------ colete de papel com ruas riscadas, rota de coral e ombreiras dobradas em leque
    mar_, mar, pet_, pet = mar, pap3, pet, ris; corta(TUNICA, 'peca("cruza"', 'peca("gola"'); corta(TUNICA, 'peca("gola"', "for l in"); troca(TUNICA, (", lat, \"lowerarm_", ", pap3, \"lowerarm_"), (".022, lae)", ".020, ris)")); roda(TUNICA)
    for i, z in enumerate((1.19, 1.33)): linha("ruah%d" % i, [(g_, z + .012 * math.sin(math.radians(g_ * 2))) for g_ in np.linspace(-180, 180, 41)], .0088, ris, .012)
    for i, g_ in enumerate((-164, -122, -62, 30, 90, 142)): linha("ruav%d" % i, [(g_ + 6 * math.sin(z * 9), z) for z in np.linspace(1.08, 1.44, 9)], .0085, ris, .012)
    linha("rota_t", ((-176, 1.12), (-160, 1.17), (-150, 1.27), (-128, 1.27), (-118, 1.37), (-92, 1.37), (-80, 1.27), (-62, 1.27), (-56, 1.17)), .014, cor, .019)
    for i, (k, z, m) in enumerate(((1.10, 1.545, pap3), (.92, 1.590, pap2))): F_ = np.linspace(0, 2 * math.pi, 15); peca("gola%d" % i, fora_de(np.array([[V((k * .105 + e_) * math.cos(f), -.032 + (k * .098 + e_) * math.sin(f), z + dz + .02 * math.sin(f)) for f in F_] for e_, dz in ((.030, .030), (.002, -.030))]), V(0, -.03, z), .010), m, {"spine_03": .55, "neck_01": .45})
    peca("gola", tubo([V(.090 * math.cos(f), -.032 + .084 * math.sin(f), 1.578 + .02 * math.sin(f)) for f in np.linspace(0, 2 * math.pi, 21)], [.036], 6, 1.), pap2, {"spine_03": .4, "neck_01": .6})
    for l, s in (("l", 1), ("r", -1)):      # ombreira dobrada: duas abas, a de baixo com a borda de coral
        H = []
        for k, (x1, z0, z1, m) in enumerate(((.300, 1.545, 1.490, 0), (.270, 1.575, 1.545, 0))):
            q = np.array([V(s * .070, -.150, z0 - .030), V(s * x1, -.105, z1), V(s * (x1 + .055), -.015, z1 - .020), V(s * x1, .085, z1), V(s * .070, .120, z0 - .010), V(s * .080, -.015, z0 + .030)]); FF = [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5)]
            H += [(q, FF, 0), (q - V(0, 0, .012), [f[::-1] for f in FF], 1), (*tubo(q[:5], [.0085], 5), 2 if k == 0 else 3)]
        peca("leque" + l, H, [pap3, pap2, cor, ris], {"spine_03": .30, "clavicle_" + l: .70})
    # ------------------------------------------------------------ calça sanfonada, como lanterna de papel
    for l in "lr":
        G = []; NS = 0
        for osso, ss in (("thigh_" + l, np.linspace(.06, .92, 5)), ("calf_" + l, np.linspace(.10, .74, 4))):
            for s in ss: q = (s if osso[0] == "t" else 1 + s) / 1.74; e = .020 + .060 * math.sin(math.pi * min(1, q) ** 1.35) ** .8 + (.046 if NS % 2 else -.004); NS += 1; G.append(membro(BC, osso, s, s + .001, -180, 180, e, 13, 2)[0][0])
        G = np.array(G); peca("calca" + l, fora_de(G, G.mean(1, keepdims=True), .008), pap, PT); peca("vinco" + l, [tubo(r + (r - r.mean(0)) * .012, [.0085], 5) for r in G[1::2]], ris, PT); anel_perna("barra" + l, "calf_" + l, .72, .82, .016, cor)
    BC2 = bvh("Corpo", "tunica", "calcal", "calcar"); troca(CALCA, ("for l in \"lr\":", "for l in \"\":"), ("BC2 = bvh", "BC2_ = bvh")); roda(CALCA)
    troca(ABA, ("[mar, pet, mae]", "[pap3, ris, pap2, cor]"), ("(.80 if nome == \"aba\" else .86) else 0", ".93 else 3 if abs(q - 4.3 - 1.1 * math.sin(u * 1.5)) < .22 else 1 if abs(q % 1.6 - .8) < .07 or abs(u % 1.5 - .75) < .05 else 0")); roda(ABA)
    for o in D:
        if o.name.startswith(("bota", "biq")): o.data.materials[0] = pap2
    aco, fio_, cou = pap3, cor, ris; roda(LUAS)
else:
    # ------------------------------------------------------------ a cabeça é o globo do céu: vidro escuro, constelações acesas por dentro e o horizonte de latão em volta
    noi, noi2, noi3 = (m_[k] for k in ("noite", "noite_e", "noite_c")); pinta("Corpo", [pel, noi, noi2, noi2], cor_corpo); D["cabeca"].data.materials[0] = noi2; c = V(0, -.062, 1.762); osso_arma(c, "head", "anel_a"); osso_arma(c, "head", "anel_b"); RG = .168; g = np.random.default_rng(12)
    peca("globo", bola(c, (RG,) * 3, 30, 20), noi2, "head", True); P3 = lambda a, e, k=1.004: c + RG * k * V(math.sin(math.radians(a)) * math.cos(math.radians(e)), -math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e))); H = []
    COSM = [[(-30, -17), (-52, 22), (-84, 30), (-112, 14), (-96, -12), (-66, -16), (-52, 22)], [(30, -17), (14, 30), (-14, 44), (-52, 22)], [(30, -17), (52, -34), (20, -44), (-20, -44), (-66, -16)], [(-112, 14), (-140, 36), (-160, 8)]]
    for L in COSM:
        for (a, e), (a2, e2) in zip(L, L[1:]): H.append((*tubo([P3(a + (a2 - a) * q, e + (e2 - e) * q) for q in np.linspace(0, 1, 6)], [.0036], 4), 0))
        H += [(*bola(P3(a, e), (.0125,) * 3, 7, 5), 1) for a, e in L if abs(a) != 30]
    for a in (-30, 30): p = P3(a, -17, 1.0); d_ = un(p - c); l_ = un(np.cross(d_, Z_)); H.append((*bola(p, (.034, .011, .013), 10, 7, (l_, d_, np.cross(l_, d_))), 2))
    for _ in range(30): H.append((*bola(P3(g.uniform(-180, 180), g.uniform(-50, 80)), (.0060,) * 3, 5, 4), 1))
    peca("constelacao", H, [noi3, estr, luz], "head"); aro = None; t_ = TRECHO[ANEIS]; exec("\n".join(x for x in t_.split("\n") if x.startswith(("def aro", "n_a, n_b"))))
    nh = un((-.12, .34, 1)); uh = un(np.cross(nh, X_)); vh = np.cross(nh, uh); LUA_ = min(np.linspace(0, 2 * math.pi, 73), key=lambda f: -((uh * math.cos(f) + vh * math.sin(f)) @ un((-.75, .66, 0)))); F_ = np.linspace(0, 2 * math.pi, 49)      # horizonte largo e chato, com a régua de graus
    peca("horizonte", fora_de(np.array([[c + r * (uh * math.cos(f) + vh * math.sin(f)) for f in F_] for r in (.183, .245)]), c + nh * 9, .012, 0, 1, 1), [lat, lae], "anel_a", True)
    peca("regua", [tubo([c + r * (uh * math.cos(f) + vh * math.sin(f)) + nh * .009 for r in (.215, .240)], [.0045], 4) for f in np.linspace(0, 2 * math.pi, 25)[:-1]], esc, "anel_a"); peca("lua", [(*bola(c + .245 * (uh * math.cos(LUA_) + vh * math.sin(LUA_)), (.034,) * 3, 10, 8), 0)], m_["papel_c"], "anel_a", True)
    peca("meridiano", [(*aro(c, (1, .16, .06), .186, .0105), 0), (*tubo([c + V(0, .05, -.170), c + V(0, .065, -.262)], [.018, .024], 7), 1)], [lat, lae], "head", True); M.cfg["aneis"] = dict(c=c.tolist(), a=nh.tolist(), b=nh.tolist(), gira=nh.tolist())
    # ------------------------------------------------------------ casaca sem manga, comprida, cruzada na frente, com gola alta de lua
    mar, pet, pee, mae = noi, lat, noi2, noi2; corta(TUNICA, 'peca("gola"', "for l in"); troca(TUNICA, ("[.018]", "[.012]"), (", lat, \"lowerarm_", ", noi2, \"lowerarm_"), (".022, lae)", ".020, lat)")); roda(TUNICA)
    peca("gola", [(*tubo([V(.105 * k * math.cos(f), -.032 + .098 * k * math.sin(f), z + .02 * math.sin(f)) for f in np.linspace(0, 2 * math.pi, 33)], [.030], 8, .9), i) for i, (k, z) in enumerate(((1.10, 1.535), (.92, 1.575)))], [noi, noi2], {"spine_03": .55, "neck_01": .45}, True)
    GL = np.array([[V((.125 + .125 * q) * math.cos(f), -.020 + (.110 + .130 * q) * math.sin(f), 1.495 + (.130 + .060 * math.sin(f)) * q) for f in np.radians(np.linspace(-48, 228, 33))] for q in np.linspace(0, 1, 6)]); peca("golao", fora_de(GL, V(0, -.02, 1.55), .012, 0, 1, 1), [noi, lat], {"spine_03": .8, "neck_01": .2}, True); peca("golao_b", tubo(GL[-1], [.0095], 6), lat, {"spine_03": .8, "neck_01": .2}, True)
    H = []
    for g_, z, k in ((-150, 1.40, 1.), (-128, 1.30, .8), (-160, 1.20, .9), (-108, 1.40, .7), (-116, 1.18, .7), (-60, 1.34, .8), (150, 1.36, 1.), (110, 1.28, .9)):
        p = tronco(g_, z, .016); f = math.radians(g_); o = V(math.cos(f), math.sin(f), 0); s_ = V(-math.sin(f), math.cos(f), 0); w = .024 * k; Q = [p + s_ * w * math.cos(a) * r + Z_ * w * math.sin(a) * r for a, r in zip(np.arange(8) * math.pi / 4, [1.3, .38] * 4)]; H.append((np.array(Q + [p + o * .006]), [(i, (i + 1) % 8, 8) for i in range(8)] + [((i + 1) % 8, i, 8) for i in range(8)]))
    peca("estrelas_t", H, lat, PT); troca(CALCA, (", cal, PT", ", noi3, PT"), ("cor)", "lat)")); roda(CALCA)
    troca(ABA, ('("aba", 104, 206, .54, 7, .022, [mar, pet, mae])', '("aba", 84, 212, .84, 11, .026, [noi, lat, noi3, noi2])'), ("NL = 9", "NL = 11"), (".146 + r0 + .085 * q, .134 + r0 + .085 * q", ".150 + r0 + .150 * q, .140 + r0 + .170 * q"), ("[1, .60, .16, .05, .015, .005, 0, 0, 0]", "[1, .60, .16, .05, .015, .006, .003, .001, 0, 0, 0]"), ("(NL - 1) * (.80 if nome == \"aba\" else .86) else 0", "9.55 else 3 if q > 7.6 + .5 * math.sin(u * 1.7) else 1 if any((u - a) ** 2 * 1.4 + (q - b) ** 2 < .035 for a, b in ((1.6, 2.4), (3.4, 4.6), (5.4, 2.8), (7.4, 4.9), (8.7, 2.5), (2.3, 6.4), (6.2, 6.7), (8.9, 6.6))) else 0")); roda(ABA)
    for o in D:
        if o.name.startswith(("bota", "biq")): o.data.materials[0] = noi2
    aco, fio_, cou = lat, m_["papel_c"], noi2; roda(LUAS)
if "sai" in globals(): salva(sai); print("SKIN OK", SK)
