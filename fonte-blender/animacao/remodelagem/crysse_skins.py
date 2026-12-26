"""As skins da CRYSSE com modelo próprio. O corpo, o colete bordado, a pegada e o tamanho da glaive são os do crysse.py, que é lido em trechos
(cada "# ------" dele é um): o golpe acerta igual.
  degelo  Degelo: a máscara rachou e mostra metade do rosto, metade da coroa virou galho com flor, o vestido é musgo pingando, a madeira da glaive apareceu
  antes   Antes do Gelo: ela ainda gente. Rosto à mostra, trança branca, casaco pesado bordado com pele na gola, glaive de ferro
uso: python crysse_skins.py <degelo|antes> <crysse original.blend> <saida.blend>      (a original é a de antes da remodelagem: git show 041f00f)"""
import sys, re, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
SK, _e, _s = sys.argv[1:4]; sys.argv = ["crysse.py", _e, _s]
TRECHO = re.split(r"(?m)^(?=# -{20,})", open(A + "/crysse.py").read().replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", "pass"))
T_CORPO, T_MASCARA, T_COROA, T_CABELO, T_VESTIDO, T_GLAIVE = range(6); ANTES = SK == "antes"
def troca(k, *pares):
    for a, b in pares: assert a in TRECHO[k], (k, a); TRECHO[k] = TRECHO[k].replace(a, b)
def roda(k): exec(compile(TRECHO[k], "crysse[%d]" % k, "exec"), globals())
if ANTES: troca(T_CORPO, ('(b == "head" and P[:, 2].max() < 1.68)', 'b == "head"'), ('b.startswith("crys_hp")', "True"))      # sem capuz e sem cristal
else: troca(T_CORPO, ('b.startswith("crys_hp")', 'b.startswith("crys_hp") or b in ("crys_sh_r", "crys_fa_r")'))      # do lado da câmera o gelo já foi
roda(T_CORPO); N_ = bpy.data.materials.get
# as cores que valem são as rampas do pxchar_crysse.py; estas só ajudam a olhar o modelo
CORES = dict(pele=(.80, .58, .50), branco=(.92, .92, .94), iris=(.20, .50, .85), boca=(.60, .26, .28), pelo=(.34, .22, .15), pelo_c=(.62, .46, .32), casaco=(.28, .09, .24), casaco_e=(.13, .05, .13), bordado=(.86, .70, .42), couro=(.20, .12, .09), madeira=(.36, .22, .13),
             madeira_c=(.56, .38, .22), ferro=(.36, .37, .42), fio=(.88, .90, .94), musgo=(.18, .34, .12), musgo_c=(.42, .60, .22), musgo_e=(.08, .17, .08), flor=(.98, .72, .80), flor_c=(1., .94, .92), miolo_f=(.96, .76, .24), folha=(.32, .58, .20), agua=(.50, .84, .92))
m_ = {k: mat(k, c) for k, c in CORES.items()}; pel = m_["pele"]; tec = N_("crysse_tecido"); LADO = -1      # LADO: o lado da câmera
def tufos(L, comp, r, m, mc, osso, nome, sem=3, cai=.55):
    """pele de bicho: tufos curtos apontando para fora e para baixo. L: lista de (ponto, para fora)"""
    g = np.random.default_rng(sem); H = []
    for p, o in L: o = un(un(o) + g.normal(0, .22, 3)); c = comp * g.uniform(.72, 1.2); H.append((*tubo([p - o * .012, p + o * c * .45 + V(0, 0, .006), p + o * c + V(0, 0, -cai * c)], [r, r * .95, .0015], 4, .75), int(g.random() < .34)))
    peca(nome, H, [m, mc], osso)
def flor(p, o, r, giro=0.):
    """cinco pétalas arredondadas e o miolo"""
    o = un(o); a = un(np.cross(o, [.3, .2, 1])); b = np.cross(o, a); H = []
    for k in range(5): f = giro + k * 2 * math.pi / 5; q = a * math.cos(f) + b * math.sin(f); H.append((*bola(p + q * r * .62 + o * .003, (r * .50, r * .40, r * .16), 7, 5, (q, np.cross(o, q), o)), 0 if k % 2 else 1))
    return H + [(*bola(p + o * .006, (r * .26,) * 3, 6, 4), 2)]
def folhinha(p, dr, nn, c, w):
    dr, nn = un(dr), un(nn); l_ = un(np.cross(dr, nn)); u = np.linspace(0, 1, 6); W = w * np.sin(u ** .8 * math.pi) + .0008; VV = []
    for a, q in zip(u, W): x = p + dr * c * a - nn * .12 * c * a * a; VV += [x + l_ * q + nn * q * .35, x, x - l_ * q + nn * q * .35, x - nn * .003]
    return np.array(VV), [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(5) for k in range(4)], 3
def ramo(p, dr, c, r, g, prof=0):
    """galho que se divide duas vezes, com flor nas pontas e folhas no caminho"""
    a = un(np.cross(dr, g.normal(size=3))); P = cubica(p, p + dr * c * .35 + a * c * .10, p + dr * c * .7 - a * c * .12, p + un(dr + a * .25) * c, 8); H = [(*tubo(P, I(np.linspace(0, 1, 8), [0, 1], [r, r * .45]), 6), 4 if prof == 0 else 5)]
    if prof < 2:
        for k, u in ((0, 4), (1, 6)): H += ramo(P[u], un(dr + g.normal(0, .42, 3) + a * (.55 if k else -.55)), c * .52, r * .55, g, prof + 1)
    o = un(P[-1] - P[-2]); H += flor(P[-1] + o * .004, un(o * .5 + V(LADO * .8, -.6, .1)), (.026, .021, .016)[prof], prof) if prof or g.random() < .9 else []
    return H + [folhinha(P[3], un(o + a), un(V(LADO, -.6, .2)), .040, .010)]
FM = [m_["flor"], m_["flor_c"], m_["miolo_f"], m_["folha"], m_["madeira"], m_["madeira_c"]]; dedos = lambda d: d[:4] in MAO
if ANTES:
    # ------------------------------------------------------------ rosto, cabelo e gola de pele
    pinta("Corpo", [tec, m_["couro"], pel, m_["casaco"]], lambda c, d: 1 if dedos(d) else 2 if d in ("head", "neck_01") else 3 if d[:5] in ("upper", "lower", "clavi") else 0); irmas.CR = CR; rosto(m_["branco"], m_["iris"], esc, csm, None, m_["boca"], boca_z=1.590)
    touca(cab, .010); penteado(cab, (180, 8), np.linspace(-168, 168, 31), r=(.009, .0155, .014, .009), alto=.008, e=.011)
    roda(T_CABELO); tira("mechas"); M.panos[:] = [p for p in M.panos if p["nome"] != "mechas"]      # só a trança: de longe, as mechas brancas da frente viravam barba
    L = [(tronco(g_, z, e), un(V(math.cos(math.radians(g_)), math.sin(math.radians(g_)), s))) for z, e, s, n in ((1.508, .002, .75, 60), (1.492, .010, .45, 66), (1.472, .017, .10, 72), (1.450, .020, -.20, 76), (1.426, .018, -.50, 76)) for g_ in np.linspace(-180, 180, n, endpoint=False) + z * 97 if not (z < 1.45 and abs((g_ + 90 + 180) % 360 - 180) < 16)]
    tufos(L, .050, .0120, m_["pelo"], m_["pelo_c"], {"spine_03": .8, "neck_01": .2}, "gola", cai=.9); L = []
    for l in "lr":      # manga dobrada em pele e cano da bota
        for osso, s, n, nm_ in (("lowerarm_", (.60, .67, .74, .81), 26, "punho"), ("calf_", (.42, .48, .54), 30, "cano")):
            L = []
            for q in s: G, c = membro(C.corpo, osso + l, q, q + .01, -180, 180, .006, n + 1, 2); L += [(p, p - x + un(t(osso + l) - h(osso + l)) * .02) for p, x in zip(G[0][:-1], c[0][:-1])]
            tufos(L, .036 if osso[0] == "l" else .042, .0095, m_["pelo"], m_["pelo_c"], osso + l, nm_ + l, 5)
        anel_perna("manga" + l, "lowerarm_" + l, .10, .60, .012, [m_["casaco"]]); anel_perna("galao" + l, "lowerarm_" + l, .46, .56, .017, [m_["bordado"]]); anel_perna("ombro" + l, "upperarm_" + l, .55, .64, .010, [m_["bordado"]])
        D["bico" + l].data.materials[0] = m_["couro"]
    pinta("Botas", [m_["couro"]], lambda c, d: 0)
    # o colete vira o peito do casaco: fecho de galão no meio, com alamares
    for k, x in enumerate(D["Veste"].data.materials): D["Veste"].data.materials[k] = m_["casaco"] if x.name.endswith("tecido") else m_["couro"]
    ac = bvh("Corpo", "Veste"); pf = lambda z, dx, e: (lambda q: np.array(q[0]) + V(0, -e, 0))(ac.ray_cast(Vector((dx, -.4, z)), Vector((0, 1, 0)))); W_ = lambda p: (lambda k: {"spine_01": 1 - k, "spine_03": k})(float(suave(1.08, 1.34, p[2]))); zs = np.linspace(1.075, 1.40, 14)
    peca("fecho", placa(np.array([[pf(z, x, .006) for x in (.016, 0, -.016)] for z in zs[::-1]]), .006), m_["bordado"], W_)
    peca("alamares", [tubo([pf(z, x, .012) for x in (-.060, -.030, 0, .030, .060)], [.0055, .0070, .0085, .0070, .0055], 6) for z in (1.13, 1.20, 1.27, 1.34)], m_["bordado"], W_)
    # ------------------------------------------------------------ casaco: abas mais longas, galão de losangos e barra de pele
    troca(T_VESTIDO, ('("saia_l", -4, 45, .60', '("saia_l", -4, 45, .66'), ('("saia_r", 184, 45, .60', '("saia_r", 184, 45, .66'), ('("saia_f", -90, 21, .62', '("saia_f", -90, 19, .48'), ('.05, .20, 7 + i)', '.006, .022, 7 + i)'), ("[sed, pra, gel, fob]", '[m_["casaco"], m_["bordado"], m_["pelo"], m_["casaco_e"], m_["pelo_c"]]'))
    a, b = TRECHO[T_VESTIDO].index("        t_ = q /"), TRECHO[T_VESTIDO].index("    veste(nome, nome"); TRECHO[T_VESTIDO] = TRECHO[T_VESTIDO][:a] + '''        t_ = q / (NL - 1) / float(I(u, us, f)); b = min(u, NC - 1 - u)
        if t_ > .885 + .012 * math.sin(u * 23): return 4 if math.sin(u * 31 + t_ * 60) > .35 else 2
        x = abs((u * 2.0) % 1 - .5) * 2; y = abs(t_ - .775) / .070
        return 1 if b < .13 or abs(t_ - .69) < .010 or abs(t_ - .862) < .010 or .55 < x + y < .95 else 0
''' + TRECHO[T_VESTIDO][b:]
    (pra, luz), _p = (m_["bordado"], m_["couro"]), (pra, luz); roda(T_VESTIDO); pra, luz = _p      # sem gelo nenhum: nada nela brilha
else:
    # ------------------------------------------------------------ a máscara rachou: do lado da câmera ela só cobre o olho, e a boca aparece
    pinta("Corpo", [tec, N_("crysse_metal"), pel], lambda c, d: 1 if dedos(d) else 2 if d == "head" and c[2] < 1.76 and c[1] < -.05 else 0); roda(T_MASCARA)
    rosto(m_["branco"], m_["iris"], esc, csm, None, m_["boca"], boca_z=1.590); tira("olho_", "iris_", "cilio_", "sobrancelha_"); tira("risca-1")
    # malha fina para a quebra ter dentes, e não degraus de faceta
    o = D["mascara"]; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True); bm.to_mesh(o.data); bm.free()
    borda = lambda x: I(x, [-.12, -.092, -.076, -.060, -.045, -.030, -.014, .004, .016, .026], [1.668, 1.630, 1.648, 1.612, 1.640, 1.600, 1.634, 1.580, 1.560, 1.50]); P = pts("mascara"); b_ = borda(P[:, 0]); perto = (P[:, 0] < .026) & (P[:, 2] < b_) & (P[:, 2] > b_ - .009); P[perto, 2] = b_[perto]
    o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update(); apaga("mascara", (P[:, 0] < .026) & (P[:, 2] < b_ - 1e-5))      # a beirada sobe até a linha da quebra
    for k, (a0, a1, z0, z1) in enumerate(((-34, -22, 1.690, 1.730), (-12, 14, 1.700, 1.725), (12, 40, 1.600, 1.630), (-52, -60, 1.686, 1.716))): peca("racha%d" % k, tubo([cola(a0 + (a1 - a0) * u + 4 * math.sin(u * 9), z0 + (z1 - z0) * u, .003) for u in np.linspace(0, 1, 6)], [.0014, .0020, .0006], 5), esc, "head")
    # ------------------------------------------------------------ coroa: do lado da câmera o gelo virou galho em flor
    roda(T_COROA); o = D["Cristais"]; aro = lambda P: np.ptp(P[:, 0]) > .15 and P[:, 2].max() < 1.80; tira_ilhas("Cristais", lambda P, b: b == "crys_cr" and P[:, 0].mean() < .012 and not aro(P)); g = np.random.default_rng(8); H = []
    for a, inc, c in ((-8, .10, .135), (-34, .30, .165), (-62, .38, .150), (-92, .45, .175), (-126, .42, .140), (-160, .25, .120)):
        f = math.radians(a); o_ = V(math.sin(f), -math.cos(f), 0); H += ramo(CR + o_ * [.112, .130, 1] + V(0, 0, .098), un(V(0, 0, 1) + o_ * inc), c, .0095, g)
    peca("galhos", H, FM, "head", True)
    # ------------------------------------------------------------ ombro e braço da câmera: musgo e flor onde havia cristal
    oss = "upperarm_r"; H = []; L = []
    for s, n in ((.02, 12), (.12, 14), (.22, 14), (.33, 12)): G, c = membro(C.corpo, oss, s, s + .01, -120, 120, .004, n, 2); L += [(p, (p - x) + V(0, 0, .03)) for p, x in zip(G[0], c[0])]
    tufos(L, .034, .0150, m_["musgo"], m_["musgo_c"], oss, "musgo_o", 6, .30)
    for k, (s, g_, r) in enumerate(((.05, 10, .030), (.10, 62, .034), (.24, 34, .027), (.20, -30, .024), (.34, 80, .023))): G, c = membro(C.corpo, oss, s, s + .01, g_, g_ + 1, .034, 2, 2); H += flor(G[0][0], G[0][0] - c[0][0] + V(0, 0, .02), r, k)
    for s, g_ in ((.0, 40), (.14, 5), (.30, 55)): G, c = membro(C.corpo, oss, s, s + .01, g_, g_ + 1, .020, 2, 2); o_ = un(G[0][0] - c[0][0]); H += [folhinha(G[0][0], un(o_ + V(0, 0, .8)), un(V(0, -1, .3)), .075, .016)]
    peca("flores_o", H, FM, oss, True)
    roda(T_CABELO)
    # ------------------------------------------------------------ vestido de musgo: a barra escorre em fios de água, com flor miúda espalhada
    troca(T_VESTIDO, ('.05, .20, 7 + i)', '.10, .30, 7 + i)'), ("{4: 6, 6: 10, 8: 16}[NC]", "{4: 5, 6: 8, 8: 13}[NC]"), ("a * q ** .75", "a * q ** .42"), ("(64, 1)", "(110, 1)"), ("np.linspace(0, 1, 64)[:, None] * f * (NL - 1)", "np.array([np.where(t_ < .66, t_, .66 + (t_ - .66) * (f - .66) / .34) for t_ in np.linspace(0, 1, 110)]) * (NL - 1)"), ("[sed, pra, gel, fob]", '[m_["musgo"], m_["musgo_c"], m_["agua"], m_["musgo_e"], m_["flor"], m_["flor_c"]]')); FL = np.random.default_rng(31); FLO = {k: [(FL.uniform(.3, n - 1.3), FL.uniform(.16, .72)) for _ in range(j)] for k, n, j in (("saia_l", 6, 6), ("saia_r", 6, 6), ("saia_f", 4, 3), ("cauda", 8, 12))}
    a, b = TRECHO[T_VESTIDO].index("        t_ = q /"), TRECHO[T_VESTIDO].index("    veste(nome, nome"); TRECHO[T_VESTIDO] = TRECHO[T_VESTIDO][:a].replace("NC=NC, NL=NL", "NC=NC, NL=NL, nome=nome, comp=comp, larg=larg") + '''        t_ = q / (NL - 1); fim = float(I(u, us, f)); lx = 2 * math.radians(larg) * .20 / (NC - 1)
        for k, (a, z) in enumerate(FLO[nome]):
            r_ = math.hypot((u - a) * lx, (t_ - z) * comp)
            if r_ < .021: return 5 if r_ < .009 else 4
        s = .77 + .03 * math.sin(u * 5.1) + .02 * math.sin(u * 13.7); x, y = u * lx, t_ * comp
        if t_ > min(s, fim - .025): return 2
        m = math.sin(x * 95 + 2.2 * math.sin(y * 41)) + math.sin(y * 78 + 2 * math.sin(x * 60 + 1.3)) + .5 * math.sin(x * 210 + y * 170)      # manchas de musgo, do mesmo tamanho para os dois lados
        return 1 if m > .55 else 3 if m < -1.0 else 0
''' + TRECHO[T_VESTIDO][b:]
    pra, _p = m_["madeira"], pra; roda(T_VESTIDO); pra = _p
    tira("broche"); p, l_, c_, o_ = base_local(-90, 1.035, .036); peca("broche", flor(p, o_, .040), FM, CI, True)
# ---------------------------------------------------------------- glaive: a mesma medida, em outro material
sv, salva = salva, lambda s: None; roda(T_GLAIVE); salva = sv; o = D["Glaive"]; me = o.data; P = pts(o); s = (P - c) @ alto; q = lambda x, a=0., b=0.: c + alto * x + e1 * a + e2 * b; e1 = un(np.cross(alto, [0, 0, 1.])); e2 = np.cross(alto, e1); w = np.abs((P - c) @ e1); me.materials.clear()
if ANTES:      # cabo de madeira, ferragem e lâmina forjada com o fio claro
    for x in (m_["madeira"], m_["ferro"], m_["fio"], m_["bordado"]): me.materials.append(x)
    cen = {}; lam = s > .215
    for f in me.polygons: z = s[list(f.vertices)].mean(); x = P[list(f.vertices)].mean(0) - q(z); f.material_index = 1 if z < -.68 else 0 if z < .13 else 3 if z < .215 else 1
    B = [tubo([q(x, .0), q(x + .012, .0)], [.030, .030], 10) for x in (-.40, -.13, .09)]; peca("cintas", [(*b, 0) for b in B], [m_["bordado"]], "i_glaive")
else:      # o gelo recuou para a lâmina: o cabo é o galho que sempre esteve ali dentro, já brotando
    for x in (m_["madeira"], N_("crysse_cristal"), m_["agua"]): me.materials.append(x)
    for f in me.polygons: z = s[list(f.vertices)].mean(); f.material_index = 0 if z < .20 else 1
    H = []; g = np.random.default_rng(5)
    for x, a in ((.165, .4), (.10, 3.0), (-.52, 1.2), (-.70, 4.2)):
        o_ = e1 * math.cos(a) + e2 * math.sin(a); p = q(x) + o_ * .018; fim = p + o_ * .045 + alto * .030; H += [(*tubo([p, (p + fim) / 2 + alto * .006, fim], [.0075, .0055, .0035], 6), 5)] + flor(fim, o_ + alto * .3, .022, a) + [folhinha(p, o_ * .6 - alto * .8, e2, .060, .013), folhinha(p, o_ * .4 + alto, e1, .055, .012)]
    peca("brotos", H, FM, "i_glaive", True)
salva(_s)
