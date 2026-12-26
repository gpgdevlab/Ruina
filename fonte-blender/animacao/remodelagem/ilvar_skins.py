"""As skins do ILVAR com modelo próprio. Corpo, túnica, botas e pegada são os do ilvar.py, que é lido em trechos (cada "# ------" dele é um);
o arco tem o mesmo tamanho e a mesma curva, para o golpe acertar igual.
  verao   Caçador de Verão: chapéu de palha, máscara de madeira, braços e canelas de fora, ombreira de palha, arco de galho vivo
  amanha  O de Amanhã: ele muito mais velho, com a máscara remendada, barba, um chifre só, pele branca gasta até a canela e o arco emendado
uso: python ilvar_skins.py <verao|amanha> <thor.blend> <saida.blend>"""
import sys, re, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
SK, _e, _s = sys.argv[1:4]; sys.argv = ["ilvar.py", _e, _s]
T = re.split(r"(?m)^(?=# -{20,})", open(A + "/ilvar.py").read().replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", "pass"))
CORPO, MASCARA, CHIFRES, PELE, TUNICA, BOTAS, MANTO, FITAS, ARCO = range(9)
def troca(k, *pares):
    for a, b in pares: assert a in T[k], (k, a); T[k] = T[k].replace(a, b)
def roda(k, ini=None, fim=None):
    """o trecho k inteiro ou só as linhas entre os dois textos"""
    x = T[k]; a = x.index(ini) if ini else 0; b = x.index(fim, a) if fim else len(x); exec(compile(x[a:b], "ilvar[%d]" % k, "exec"), globals())
VERAO = SK == "verao"
if VERAO: troca(CORPO, ('if d in ("head", "neck_01"): return 5', 'if d == "head": return 5\n    if d == "neck_01" or d[:5] in ("upper", "lower", "calf_"): return 4'))
roda(CORPO)
# as cores que valem são as rampas do pxchar_ilvar.py; estas só ajudam a olhar o modelo
pal = mat("palha", (.80, .60, .28)); pal2 = mat("palha_c", (.94, .80, .48)); pal3 = mat("palha_e", (.46, .30, .14)); fol = mat("folha", (.30, .52, .16)); tin = mat("tinta", (.46, .12, .08)); rem = mat("remendo", (.55, .50, .46)); bar = mat("barba", (.92, .84, .66)); cap = mat("capa", (.70, .68, .70)); cap2 = mat("capa_e", (.40, .38, .44))
for n_, c_ in (dict(pelo=(.10, .06, .05), pelo_c=(.18, .11, .08), osso=(.82, .64, .40), osso_e=(.34, .18, .10), tunica=(.36, .44, .26), tunica_e=(.20, .26, .17), calca=(.62, .54, .40), couro=(.44, .27, .15), couro_c=(.70, .50, .28), chifre=(.40, .28, .16), lamina=(.36, .62, .30), fio=(.86, .96, .62), pele=(.50, .30, .20))
               if VERAO else dict(pelo=(.62, .60, .62), pelo_c=(.86, .84, .84), osso=(.60, .54, .48), tunica=(.16, .20, .30), tunica_e=(.08, .10, .17), calca=(.14, .14, .18))).items(): mat(n_, c_)
# ---------------------------------------------------------------- máscara
if VERAO:      # madeira talhada: mais comprida e lisa, sem focinho de bicho, com veios e uma faixa pintada
    troca(MASCARA, ("[0, .002, .004, .030, .056, .056, .044]", "[0, .003, .006, .014, .022, .020, .010]"), (".016 * g_(v, .345, .055)", ".010 * g_(v, .345, .045)"), ("(.022 * g_(x, .44, .10) + .009 * abs(math.sin(u * 16)))", "(.012 * (1 - x * x))"))
    x_ = T[MASCARA]; T[MASCARA] = "\n".join(l for l in x_.split("\n") if not l.lstrip().startswith(("peca(\"narina", "peca(\"risco")))
    roda(MASCARA)
    for l, s in (("l", 1), ("r", -1)):
        peca("veio" + l, [tubo([masc(s * (u0 + .05 * math.sin(v * 7 + k)), v, .0068) for v in np.linspace(a_, b_, 9)], [.0012, .0030, .0012], 5, .5) for k, (u0, a_, b_) in enumerate(((.13, .60, .96), (.34, .66, .95), (.56, .64, .90), (.80, .30, .74), (.16, .02, .28)))], oss2, "head")
        peca("sobrolho" + l, tubo([masc(s * u, .335 + .10 * (u - .42) ** 2 + .02 * u, .008) for u in np.linspace(.10, .82, 9)], [.004, .0085, .004], 6, .6), oss, "head", True)
        gt = np.array([[masc(s * u, v + .05 * (u - .5), .0062) for u in np.linspace(0, .97, 15)] for v in np.linspace(.385, .590, 9)]); peca("tinta" + l, fora_de(gt, CR_, .003), tin, "head", True)
    peca("nariz", tubo([masc(0, v, .006) for v in np.linspace(.36, .74, 8)], [.005, .0085, .0125], 7, .8), oss, "head", True); peca("boca", tubo([masc(u, .855 + .015 * u * u, .0068) for u in np.linspace(-.40, .40, 9)], [.0015, .0042, .0015], 6, .5), oss2, "head", True)
else:
    roda(MASCARA)
    fenda = ((.30, .0), (.24, .08), (.33, .17), (.27, .26), (.22, .34)); peca("fenda", tubo([masc(-u, v, .005) for u, v in fenda], [.0030, .0046, .0020], 5, .5), vaz, "head")      # do lado que a câmera vê
    peca("ponto", [tubo([masc(-u - .085, v - .006, .004), masc(-u, v, .015), masc(-u + .085, v + .006, .004)], [.0030, .0036, .0030], 5) for u, v in ((.27, .045), (.29, .125), (.30, .215))], rem, "head", True)
    gp = np.array([[masc(-u, v + .05 * (u - .6), .008) for u in np.linspace(.50, .90, 8)] for v in np.linspace(.60, .74, 6)]); peca("chapa", fora_de(gp, CR_, .006), rem, "head", True); peca("rebites", [(*bola(masc(-u, v, .016), (.0055, .0055, .0055), 7, 5), 0) for u, v in ((.55, .625), (.84, .640), (.56, .712), (.84, .725))], oss2, "head", True)
# ---------------------------------------------------------------- cabeça
if VERAO:
    troca(PELE, ("range(84, -56, -12)", "range(12, -44, -11)")); roda(PELE)      # do cabelo só aparece a nuca, debaixo do chapéu
    INC = np.deg2rad(13); ct, st = math.cos(INC), math.sin(INC); CH = V(0, -.046, 1.842); az_ = np.linspace(0, 2 * math.pi, 73); rch = np.random.default_rng(4)
    def cha(a, r, z): p = V(math.sin(a) * r * .95, -math.cos(a) * r * 1.06, z); p[:2] *= 1 - .20 * float(suave(.13, .22, r)) * max(0, math.cos(a)) ** 2; return CH + V(p[0], p[1] * ct + p[2] * st, -p[1] * st + p[2] * ct)      # a aba da frente sobe: os olhos ficam à mostra
    ond = lambda a: .016 * np.sin(2 * a + .6) + .009 * np.sin(5 * a)
    copa = [(.118, -.004), (.118, .014), (.111, .038), (.101, .064), (.089, .090), (.074, .114), (.052, .132), (.026, .140), (.003, .141)]; aba = [(.118, -.004), (.142, -.006), (.166, -.012), (.190, -.020), (.212, -.030), (.230, -.042)]; H = []
    def tecida(L_, e, on, alt):
        """palha em voltas: cada volta alterna o tom de poucas em poucas casas, como trança costurada em espiral"""
        G = np.array([[cha(a, r + (ond(a) * .6 if on and i == len(L_) - 1 else 0), z + (ond(a) * i / len(L_) if on else 0)) for a in az_] for i, (r, z) in enumerate(L_)]); n, m = G.shape[:2]; N = normais(G, False); s = np.sign((N * ((G - CH) * [1, 1, 1] + [0, 0, .2])).sum()); N *= s; k = 0; q = []
        for i in range(n - 1):
            for j in range(m - 1):
                v = np.array([G[i, j], G[i, j + 1], G[i + 1, j + 1], G[i + 1, j]]); nn = np.array([N[i, j], N[i, j + 1], N[i + 1, j + 1], N[i + 1, j]]); sob = .003 * ((i * 2 + j // 3) % 2); q.append((np.vstack([v + nn * (e + sob), v - nn * e]), [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], (i + j // 3 + alt) % 3 % 2))
        return q
    peca("chapeu", tecida(copa, .004, False, 0) + tecida(aba, .004, True, 1), [pal, pal2], "head")
    for k in range(70): a = k / 70 * 2 * math.pi + rch.uniform(-.03, .03); r0 = .220 + ond(a) * .6; p0 = cha(a, r0, -.041 + ond(a)); p1 = cha(a + rch.uniform(-.06, .06), r0 + rch.uniform(.018, .042), -.050 + ond(a) - rch.uniform(0, .012)); H.append((*tubo([p0, (p0 + p1) / 2 + V(0, 0, .002), p1], [.0046, .0038, .0012], 4), k % 3 % 2))
    peca("aba_p", H, [pal, pal2], "head"); fx = np.array([[cha(a, r + .006, z) for a in az_] for r, z in ((.1175, .003), (.117, .010), (.1145, .018))]); peca("faixa_ch", fora_de(fx, CH, .006), pal3, "head", True)
    def folha_(b, dr, nn, c, w, m=0):
        """folha de uma nervura: losango comprido, dobrado no meio"""
        dr, nn = un(dr), un(nn); l_ = un(np.cross(dr, nn)); u = np.linspace(0, 1, 7); W = w * np.sin(u ** .8 * math.pi) + .0008; VV = []
        for a, q in zip(u, W): p = b + dr * c * a - nn * .10 * c * a * a; VV += [p + l_ * q + nn * q * .35, p, p - l_ * q + nn * q * .35, p - nn * .003]
        n = len(u); return np.array(VV), [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(n - 1) for k in range(4)], m
    b_ = cha(math.radians(-118), .124, .020); peca("folhas_ch", [folha_(b_, V(-.35, .55, z), V(-1, -.2, .2), c, .017) for z, c in ((.55, .085), (.10, .070), (.95, .062))], fol, "head", True)
else:      # quase todo o chifre se foi: um toco enfaixado e uma raiz
    roda(CHIFRES, None, 'peca("chifre_r"'); peca("chifre_r", chifre(-1, .56, (.085, .075)), [chi, oss], "head", True); peca("chifre_l", chifre(1, .20, (.085, .090)), [chi, oss], "head", True)
    a, d_ = cabeca_em(-48, 1.830); cz = cubica(a - d_ * .012, a + V(-.040, -.035, .085), a + V(-.085, .070, .200), a + V(-.075, .230, .165), 60); peca("faixa_ch", [(*torno(cz[i], un(cz[i + 1] - cz[i - 1]), [(-.0068, r_ - .004), (-.004, r_), (.004, r_), (.0068, r_ - .004)], 10), 0) for i, r_ in ((14, .0335), (17, .0328), (20, .0322), (23, .0315))], rem, "head", True)
    roda(PELE)
    BB = []; rb = np.random.default_rng(9)      # barba comprida, que sai de baixo da máscara e balança
    for i, g_b in enumerate(np.linspace(-1, 1, 15)):      # em volta do queixo inteiro: só na ponta, de lado, virava uma tromba
        x = .078 * math.sin(g_b * 1.5); a = V(x, -.140 + .085 * (1 - math.cos(g_b * 1.5)), 1.640 + .025 * g_b * g_b); c = (.225 - .070 * g_b * g_b) * rb.uniform(.90, 1.08); BB.append((np.array([a, a + V(x * .18, -.022, -.05), a + V(x * .10, -.030, -.6 * c), a + V(-x * .30, -.012, -c)]), [.013, .0185, .014, .002], 6, .75, None))
    fios("barba", BB, bar, osso="head", linhas=5, prende=(1, .30, .14, .08, .05), vento=.35, peso=1.6, bate=("tronco",), folga=.040, cai=2.0, cabelo=False)
# ---------------------------------------------------------------- roupa
if VERAO: troca(TUNICA, ('nome, g0, g1, comp in (("barra_t", 14, 166, .300),)', 'nome, g0, g1, comp in (("barra_t", 14, 166, .240),)'))
else: T[TUNICA] = T[TUNICA].replace('for nome, g0, g1, comp in (("barra_t", 14, 166, .300),):', "for nome, g0, g1, comp in ():")      # a capa já cobre as costas
roda(TUNICA)
if VERAO:
    troca(BOTAS, ('"calf_" + l, .20, .90', '"calf_" + l, .50, .92'), ("enumerate((.42, .74))", "enumerate((.58, .78))"), ('"calf_" + l, .17, .008, 13, .060, .017', '"calf_" + l, .485, .006, 17, .045, .009'))
    pel_g, pel2_g = pel, pel2; pel, pel2 = pal, pal2; roda(BOTAS); pel, pel2 = pel_g, pel2_g
    for l in "lr": anel_perna("dobra_c" + l, "calf_" + l, .02, .075, .012, cal)      # a calça para logo abaixo do joelho
    roda(MANTO, None, "GO = np.array"); GS = GM[:7]; NS = normais(GS, False); NS *= np.sign((NS * (GS - GM.mean((0, 1)))).sum()); peca("ombreira", placa(GS, .010, 0), pal, PM, True); H = []; rp = np.random.default_rng(12)
    for s, n, c, r in ((6, 66, .125, .0100), (4.2, 58, .120, .0100), (2.4, 48, .110, .0100), (.9, 38, .090, .0090)):
        for i in range(n):
            u = ((i + rp.uniform(.3, .7)) / n) * 48; a, b = min(int(s), 5), int(u); p = GS[a, b] * (1 - s + a) + GS[a + 1, b] * (s - a); nn = NS[a, b]; ds = un(un(GS[a + 1, b] - GS[a, b]) + V(0, 0, -.55)); q = rp.uniform(.80, 1.18) * c; H.append((*tubo([p - ds * .012, p + ds * q * .35 + nn * .012, p + ds * q * .75 + nn * .012, p + ds * q + nn * .006], [r, r, r * .8, .0015], 4, .6), int(rp.integers(0, 6)) // 2 if i % 7 else 2))
    peca("palhas", H, [pal, pal2, pal3], PM); gl = lambda f: V(math.cos(f) * .098, -.038 + math.sin(f) * .100, 1.612 + .022 * math.sin(f))
    for k in (0, 1): fs = np.linspace(0, 2 * math.pi, 97); peca("corda_g%d" % k, tubo([gl(f) + (V(math.cos(f), math.sin(f), 0) * math.cos(f * 16 + k * math.pi) + V(0, 0, 1) * math.sin(f * 16 + k * math.pi)) * .0085 for f in fs], [.0115], 7), pal2 if k else pal, {"spine_03": .5, "neck_01": .5}, True)
    troca(FITAS, ("a = V(x, .130, 1.33)", "a = V(x, .150, 1.40)")); roda(FITAS)
else:
    roda(BOTAS); roda(MANTO, None, "NL, NC = 8, 11")
    NL, NC = 13, 13; OMB = lambda p: {"spine_03": .75, "clavicle_l": .25 * float(suave(-.12, .12, p[0])), "clavicle_r": .25 * float(1 - suave(-.12, .12, p[0]))}; COMP = .86
    G = np.array([[elipse(g_, 1.455 - COMP * q, I(q, [0, .16, .45, 1], [.170, .205, .235, .285]), I(q, [0, .16, .45, 1], [.128, .162, .205, .275]), -.015) for g_ in np.linspace(12, 168, NC)] for q in np.linspace(0, 1, NL)])
    pano("costas", G, "spine_03", OMB, [1, .70, .14, .035, .012, .006, .004, .003, .002, .002, .001, .001, .001], folga=.026, vento=.50, bate=("tronco", "bracos", "pernas"), peso=2.6, dobra=.13, dentro=.25, inercia=.16)
    us = np.linspace(0, NC - 1, 97); rc = np.random.default_rng(21); rasgo = np.zeros(97)      # barra comida pelo tempo: tiras de comprimentos diferentes
    for c_, w_, f_ in ((8, 3, .10), (19, 2, .16), (31, 4, .07), (43, 2, .19), (55, 3, .11), (66, 2, .15), (78, 4, .08), (89, 2, .14)): rasgo = np.maximum(rasgo, f_ * np.clip(1 - np.abs(np.arange(97) - c_) / w_, 0, 1))
    fim = .985 - .10 * np.abs(np.linspace(-1, 1, 97)) ** 2 - rasgo - rc.uniform(0, .012, 97); veste("costas", "costas", np.tile(us, (52, 1)), np.linspace(0, 1, 52)[:, None] * fim * (NL - 1), .010, [cap, cap2, cap2], 0, 1, 2, desloca=.004, pinta_=lambda u, q: 2 if q > (NL - 1) * .93 or (abs(u - 8.4) < .62 and 5.6 < q < 7.3) or (abs(u - 3.4) < .55 and 8.3 < q < 9.7) else 0)
    roda(MANTO, "def pelo_no_pano", "pelo_no_pano(\"costas_p\""); pelo_no_pano("costas_p", G, [(u, q * (NL - 1), rg.uniform(.070, .10), .023, int(rg.random() < .35)) for q, n in ((.01, 12), (.07, 13), (.135, 13), (.20, 13)) for u in [(i + rg.uniform(.2, .8)) / n * (NC - 1) for i in range(n)]])
    roda(FITAS, "def fita", "H = []"); H = []; u_ = np.linspace(0, 1, 18)      # sobraram duas, amarradas no toco do chifre
    for k, (c, ab, y, g0) in enumerate(((.90, -.05, .52, .4), (.66, .06, .40, 2.0))):
        a = cz[25] + V(0, .012, -.012 * k); p = cubica(a, a + V(ab * .3, .14, -.02), a + V(ab * .8, y * .8, -c * .35), a + V(ab, y, -c * .78), 18); p[:, 1] += .050 * np.sin(u_ * 9 + g0) * u_; p[:, 2] += .040 * np.cos(u_ * 9 + g0) * u_; H.append(fita(p, .027, g0))
    fios("fitas", H, [f1, f2, f3], osso="head", linhas=11, prende=(1, .35, .09, .040, .022, .014, .010, .008, .006, .005, .004), vento=.80, peso=.70, dobra=.12, cai=1.3, onda=.16, bate=("tronco", "pernas"), folga=.060, cabelo="fita"); peca("no_f", (*bola(cz[25], (.024, .022, .022), 9, 7), 0), f1, "head", True)
# ---------------------------------------------------------------- arco: a mesma curva e o mesmo fio, em outro material
roda(ARCO, None, "xs = np.linspace(-.36"); xs = np.linspace(-.36, .36, 49); rq = np.random.default_rng(5)
def lam(s, w_, ws, cs_=(.014, .010, .002)):
    X = np.linspace(.265, .640, 28); w = I(X, w_, ws); cs = I(X, [.265, .44, .640], cs_); VV = []
    for x, a, b in zip(X, w, cs): m = MEIO(x) if x < .60 else MEIO(.60) + (x - .60) * 1.1; VV += [q(s * x, m + a), q(s * x, m + a * .45, b), q(s * x, m - .016 * min(1, a / .02), b * .8), q(s * x, m - .016 * min(1, a / .02), -b * .8), q(s * x, m + a * .45, -b)]
    n = len(X); F = [(i * 5 + k, i * 5 + (k + 1) % 5, i * 5 + 5 + (k + 1) % 5, i * 5 + 5 + k) for i in range(n - 1) for k in range(5)]; return [(np.array(VV), [f for j, f in enumerate(F) if j % 5 in (1, 2, 3)] + [tuple(range(5)), tuple(range(5 * n - 5, 5 * n))], 2), (np.array(VV), [f for j, f in enumerate(F) if j % 5 in (0, 4)], 3)]
if VERAO:      # galho com nós e brotos; a lâmina é um espinho chato que cresceu dele
    no = lambda x: sum(.0070 * math.exp(-((x - c) / .013) ** 2) for c in (-.31, -.21, -.105, .095, .185, .275)); pt.append((*tubo([q(x, MEIO(x) + .005 * math.sin(x * 31), .004 * math.sin(x * 23)) for x in xs], [I(abs(x), [0, .06, .10, .20, .36], [.0165, .0170, .0215, .0185, .0135]) + no(x) for x in xs], 8, .9, e1), 0))
    for x in np.arange(-.058, .059, .0145): pt.append((*torno(q(x, MEIO(x)), d, [(-.008, .0165), (-.005, .0205), (.005, .0205), (.008, .0165)], 9), 5))
    for x, b, c in ((-.21, -1, .075), (.185, 1, .085), (.275, -1, .060)):      # brotos para trás, longe do fio
        p0 = q(x, MEIO(x) - .010); p1 = q(x + .035 * np.sign(x), MEIO(x) - .055, b * .020); pt.append((*tubo([p0, (p0 + p1) / 2 + e2 * .004, p1], [.0075, .0055, .0035], 6), 0))
        for k in (-1, 0, 1): V_, F_, _ = folha_(p1, -e1 * .7 + d * np.sign(x) * (.5 + .4 * k) + e2 * b * .5 * k, e2 * b + e1 * .2, c * (1 - .15 * abs(k)), .016); pt.append((V_, F_, 4))
    for s in (1, -1): pt += lam(s, [.265, .30, .35, .42, .50, .57, .61, .640], [.013, .028, .046, .054, .046, .030, .016, .001], (.013, .012, .002))
    peca("arco", pt, [chi, cou2, aco, fio_, fol, pal2], "lanca")
else:      # partiu no braço de baixo e foi emendado: duas talas, corda em volta e a lâmina com dentes no fio
    pt.append((*tubo([q(x, MEIO(x) + (.010 * math.exp(-((x + .205) / .012) ** 2))) for x in xs], [I(abs(x), [0, .06, .10, .20, .36], [.0165, .0170, .0230, .0185, .0125]) for x in xs], 9, .85, e1), 0))
    for x in np.arange(-.058, .059, .0165): pt.append((*torno(q(x, MEIO(x)), d, [(-.009, .0165), (-.006, .0205), (.006, .0205), (.009, .0165)], 9), 1))
    for b in (-1, 1): pt.append((*tubo([q(x, MEIO(x) + .004 * b, .021 * b) for x in np.linspace(-.295, -.125, 6)], [.006, .008, .008, .006], 6), 6))
    for x in (-.275, -.260, -.245, -.215, -.200, -.185, -.160, -.145): pt.append((*torno(q(x, MEIO(x)), un(q(x + .01, MEIO(x + .01)) - q(x - .01, MEIO(x - .01))), [(-.0066, .026), (-.004, .0300), (.004, .0300), (.0066, .026)], 10), 5))
    for x in (.085, .295): pt.append((*torno(q(x, MEIO(x)), un(q(x + .01, MEIO(x + .01)) - q(x - .01, MEIO(x - .01))), [(-.013, .018), (-.009, .0245), (.009, .0245), (.013, .018)], 9), 4))
    pt += lam(1, [.265, .30, .36, .44, .468, .480, .492, .54, .61, .640], [.016, .034, .050, .052, .049, .034, .047, .038, .017, .001]) + lam(-1, [.265, .30, .36, .385, .400, .415, .47, .505, .518, .532, .58, .61, .640], [.016, .034, .048, .048, .026, .047, .049, .044, .024, .040, .026, .017, .001])
    peca("arco", pt, [chi, cou2, aco, fio_, oss, cou2, rem], "lanca")
osso_arma(q(.56, -.12), "lanca", "arma"); osso_arma(q(-.56, -.12), "lanca", "arma_b")
if not VERAO: troca(ARCO, ('"solta_do_braco": ["barra_t"]', '"solta_do_braco": ["costas"], "cauda": {"costas": ["crouch_kick", "gancho", "knockdown", "rola"]}'))
roda(ARCO, 'M.cfg["lanca"] = dict')
