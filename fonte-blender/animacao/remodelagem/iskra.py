"""ISKRA pela referência do dono do jogo: moça de capuz e véu brancos manchados de vermelho, franja preta, olhos azuis, vestido branco leve e
fitas compridas voando dos braços. O cajado de garra é dela e ficou, agora passando pela palma (antes atravessava os nós dos dedos).
uso: python iskra.py <iskra.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa
ent, sai = sys.argv[1:3]; ESC = 1.24; abre(ent, "iskra"); D["Body"].name = "Corpo"; tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Corpo", "Cajado")]); apoio(ESC, {"thigh": 1.03, "upperarm": 1.04}); rg = np.random.default_rng(11)
for m in list(bpy.data.materials):      # a textura antiga vinha com sangue pintado no rosto
    if m.name in ("iskra_pele", "iskra_veste", "iskra_veu", "iskra_tunica"): m.name = "antigo_" + m.name
pele = mat("pele", (.90, .72, .66)); cab = mat("cabelo", (.03, .03, .045)); veu = mat("veu", (.92, .91, .90)); tun = mat("tunica", (.80, .79, .82)); ves = mat("veste", (.46, .46, .54)); san = mat("sangue", (.55, .03, .04)); cou = mat("couro", (.22, .13, .09)); cob = mat("cobre", (.62, .32, .15)); oss = mat("osso", (.80, .74, .60)); ped = mat("pedra", (.08, .075, .09))
bra = mat("olho", (.95, .95, .97)); iri = mat("iris", (.12, .48, .95)); esc = mat("escuro", (.03, .02, .03)); sbr = mat("sobrancelha", (.05, .04, .06)); boc = mat("boca", (.68, .22, .24)); som = mat("sombra", (.55, .30, .34))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 0
    if d[:4] in MAO: return 0
    if d[:8] == "lowerarm": return 0 if np.linalg.norm(c - h(d)) < .10 else 1
    return 1
pinta("Corpo", [pele, ves], cor_corpo); rosto(bra, iri, esc, sbr, som, boc)
for k, (g0, z0, z1) in enumerate(((-24, 1.625, 1.500), (-33, 1.585, 1.535))): peca("lagrima%d" % k, tubo([C.R.cola(g0 - 5 * u, z0 + (z1 - z0) * u, .0012) for u in np.linspace(0, 1, 9)], [.0050, .0042, .0036, .0050, .0015], 5, .5), san, "head")
def respingo(sem, lim, n=9, r=(.25, .7)):
    """manchas de sangue de um pano: bainha encharcada que escorre para baixo mais gotas soltas. u e q já em unidades do pano, de 0 a 1"""
    g = np.random.default_rng(sem); f = g.uniform(0, 6.28, 4); P = [(g.uniform(0, 1), g.uniform(.10, .75), g.uniform(*r) * .10) for _ in range(n)]
    def m(u, q):
        borda = lim + .07 * math.sin(u * 9 + f[0]) + .05 * math.sin(u * 23 + f[1]) + .035 * math.sin(u * 41 + f[2]); return q > borda or any((u - a) ** 2 + ((q - b) * (.55 if q > b else 1.3)) ** 2 < c * c for a, b, c in P)
    return m
# ---------------------------------------------------------------- corpete drapeado, faixa cruzada e cinto de corda com pingentes de osso
TR = ("spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r")
casca("corpete", "Corpo", lambda P, o: (np.isin(o, TR) | (np.char.startswith(o.astype(str), "upperarm") & (np.abs(P[:, 0]) < .175))) & (P[:, 2] > .955) & (P[:, 2] < np.where(P[:, 1] < -.05, 1.365 + np.abs(P[:, 0]) * .35, 1.43)), .012, tun, apara=16); C.tr = so_tronco("Corpo", "corpete"); PT = pele_de("Corpo", mistura=({"spine_03": 1.}, .1)); BA = pele_de("Corpo", mistura=({"spine_01": .5, "pelvis": .5}, .5))
for k, (a, b) in enumerate((((-150, 1.075), (-52, 1.345)), ((-30, 1.075), (-128, 1.345)))):      # transpasse: pregas que cruzam o peito
    for j in range(3): peca("prega%d%d" % (k, j), tubo([tronco(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - .024 * j, .004 + .003 * k) for u in np.linspace(0, 1, 12)], [.008, .013, .011, .006], 6, .55), veu if j % 2 == 0 else tun, PT, True)
for i, z in enumerate((1.070, 1.046, 1.022)): peca("faixa%d" % i, fora_de(lisa(cinta(z - .013, z + .013, .012 + .003 * (i % 2)), 4, True), V(0, -.03, z), .010), veu if i != 1 else san, BA, True)
ct = [tronco(g_, .988 - .020 * math.sin(math.radians(-g_)) * (g_ < 0), .020) for g_ in np.linspace(-180, 180, 49)]; peca("corda", [tubo(ct, [.0095], 7), tubo([p + V(0, 0, .010 * math.sin(i * 1.6)) + un(p * [1, 1, 0]) * .006 for i, p in enumerate(ct)], [.0055], 5)], cou, "pelvis", True)
H = []
for g_, c in ((-128, .115), (-112, .165), (-98, .10), (-58, .13), (-170, .12), (150, .10)):      # ossos e contas pendurados
    p, l, c_, o = base_local(g_, .972, .034); H += [(*tubo([p, p - c_ * c * .55], [.0035], 5), 0), (*bola(p - c_ * c * .5, (.0105, .0105, .010), 7, 5), 1), (*tubo([p - c_ * c * .55, p - c_ * c * .8 + o * .005, p - c_ * c * 1.15 + o * .012], [.0085, .011, .002], 6), 2)]
peca("pingentes", H, [cou, cob, oss], "pelvis", True)
# ---------------------------------------------------------------- cabelo: franja reta e duas mechas compridas na frente do peito
irmas.CR = CR; touca(cab, .010); H = []
for az in np.linspace(-66, 66, 17):
    p, d = cranio(az, 52, .010); q, dq = cranio(az * .92, -1 + 5 * abs(az) / 66 + 2.0 * math.sin(az * .9), .013); m_, dm = cranio(az * .97, 30, .019); H.append((cubica(p - d * .004, (p + m_) / 2 + d * .010, m_ + V(0, 0, -.018), q, 8), [.008, .0125, .0135, .010, .004], 6, .55, None))
fios("franja", H, cab, linhas=4, prende=(1, .45, .24, .15), bola_=(CR + V(0, -.012, -.010), .092), vento=.25); H = []
for s in (1, -1):
    for j, (az, el, c) in enumerate(((62, 20, .40), (72, 14, .44), (83, 8, .37))):
        p, d = cranio(s * az, el, .012); k = V(s * (.074 + .012 * j), -.112 + .012 * j, 0); H.append((cubica(p - d * .004, p + d * .012 + V(0, -.012, -.06), k + V(0, 0, 1.43), k * [1.05, 1.18, 0] + V(0, 0, p[2] - c), 14), [.009, .015, .017, .015, .009, .002], 6, .65, None))
fios("mecha", H, cab, linhas=7, prende=(1, .55, .16, .05, .022, .013, .009), bola_=CRANIO, vento=.40, peso=1.6)
# ---------------------------------------------------------------- capuz de pano grosso: arcos da testa até a nuca, com a barra dobrada
A_ = [(-.128, .092, 1.700, 1.452, .072), (-.112, .108, 1.722, 1.440, .086), (-.080, .122, 1.735, 1.432, .098), (-.030, .128, 1.738, 1.428, .108), (.020, .122, 1.722, 1.426, .110), (.060, .100, 1.690, 1.428, .104), (.088, .066, 1.640, 1.432, .080), (.100, .022, 1.575, 1.440, .030)]; G = []
for j, (y, w, zt, zb, wb) in enumerate(A_):
    ln = []
    for u in np.linspace(-1, 1, 33):
        a = abs(u); zc = zt - w * 1.02
        if a < .5: f = a / .5 * math.pi / 2; x, z = w * math.sin(f), zc + (zt - zc) * math.cos(f)
        else: k = (a - .5) / .5; x, z = w + (wb - w) * suave(0, 1, k), zc + (zb - zc) * k
        ln.append(V(math.copysign(x, u) if a > 0 else 0, y + .020 * (1 - math.cos(a * math.pi)) * (j < 3) * .8 + .006 * math.sin(u * 7 + j * 1.3) * (j > 1), z))
    G.append(ln)
G = lisa(G, 2); B0 = np.array([[I(j, np.arange(8), G[:, i, k]) for k in range(3)] for j in np.linspace(0, 7, 40) for i in range(33)]).reshape(40, 33, 3); B0 = np.stack([[I(np.linspace(0, 32, 81), np.arange(33), ln[:, k]) for k in range(3)] for ln in B0]).transpose(0, 2, 1); mc = respingo(3, 2., 9, (.35, .8)); PH = lambda p: (lambda k: {"head": k, "neck_01": (1 - k) * .5, "spine_03": (1 - k) * .5})(float(suave(1.445, 1.515, p[2])))
N_ = np.cross(np.gradient(B0, axis=1), np.gradient(B0, axis=0)); N_ *= np.sign((N_ * (B0 - V(0, -.03, 1.58))).sum()); N_ /= np.linalg.norm(N_, axis=-1, keepdims=True) + 1e-9; pass
pt = placa(B0 if (np.cross(np.gradient(B0, axis=1), np.gradient(B0, axis=0)) * N_).sum() > 0 else B0[:, ::-1], .010, 0); P, F, *_ = pt[0]; dentro = lambda f: (lambda c: mc(.5 + math.atan2(c[0], c[2] - 1.56) / 6.28, (c[1] + .13) / .24))(np.mean([P[v] for v in f], 0))
peca("capuz", [(P, F, 0)] + [(a, b, 0) for a, b, *_ in pt[1:]], [veu, san], PH, True); me = D["capuz"].data; me.polygons.foreach_set("material_index", [1 if i < len(F) and dentro(f) else 0 for i, f in enumerate([tuple(p.vertices) for p in me.polygons])]); me.update()
peca("barra", tubo(G[0] + V(0, -.004, 0), [.0105, .0125, .0125, .0105], 7, .85), veu, PH, True)
OM = lambda g_, q: (lambda f: V(math.cos(f) * I(q, [0, .45, 1], [.082, .150, .212]), -.020 + math.sin(f) * I(q, [0, .45, 1], [.082, .108, .138]), I(q, [0, .45, 1], [1.468, 1.436, 1.335]) + .010 * math.sin(3 * f + 1) * q - .020 * max(0, -math.sin(f)) * q))(math.radians(g_))
GM = lisa([[OM(g_, q) for g_ in np.linspace(-180, 180, 49)] for q in np.linspace(0, 1, 9)], 2, True); BC = bvh("Corpo", "corpete")
for j in range(9):
    for i in range(49):
        p = GM[j, i]; c = V(p[0] * .55, -.02, p[2] - .03); d = un(p - c); x = BC.ray_cast(Vector(c + d * .3), Vector(-d)); r = (np.array(x[0]) - c) @ d + .016 if x[0] else 0; GM[j, i] = c + d * max(r, (p - c) @ d)
mm = respingo(21, .84, 6, (.4, .8)); GM = lisa(GM, 2, True); GM = np.stack([[I(np.linspace(0, 48, 145), np.arange(49), ln[:, k]) for k in range(3)] for ln in np.stack([[I(np.linspace(0, 8, 21), np.arange(9), GM[:, i, k]) for k in range(3)] for i in range(49)]).transpose(2, 0, 1)]).transpose(0, 2, 1); L = fora_de(GM, V(0, -.02, 1.38), .011); peca("mantelete", L, [veu, san], pele_de("Corpo", n=16, mistura=({"spine_03": 1.}, .35)), True); me = D["mantelete"].data; nq = 20 * 144; me.polygons.foreach_set("material_index", [1 if i % nq < nq and i < 2 * nq and mm((i % nq % 144) / 144, (i % nq // 144) / 20) else 0 for i in range(len(me.polygons))]); me.update()
# ---------------------------------------------------------------- véu: pano comprido nas costas, de bainha rasgada e encharcada
OMB = lambda p: {"spine_03": .74, "clavicle_l": .26 * float(suave(-.12, .12, p[0])), "clavicle_r": .26 * float(1 - suave(-.12, .12, p[0]))}
NL, NC = 13, 13; G = [[elipse(g_, 1.405 - 1.02 * q, I(q, [0, .2, 1], [.165, .215, .30]) * (1 + .06 * q * math.sin(math.radians(g_) * 8)), I(q, [0, .2, 1], [.118, .150, .25]) * (1 + .10 * q * math.sin(math.radians(g_) * 8)), -.012) for g_ in np.linspace(24, 156, NC)] for q in np.linspace(0, 1, NL)]
pano("veu", G, "spine_03", OMB, [1, .9, .10, .012] + [0] * 9, folga=.026, vento=1.15, bate=("tronco", "pernas", "bracos"), peso=.95, dobra=.09, dentro=.30)
us = np.linspace(0, NC - 1, 109); fim = 1 - .03 * np.abs(np.sin(us * 2.1))
for c, w, f in zip(np.linspace(.4, 11.6, 11) + rg.uniform(-.35, .35, 11), rg.uniform(.25, .60, 11), rg.uniform(.06, .24, 11)): fim -= f * np.clip(1 - np.abs(us - c) / w, 0, 1)
mv = respingo(5, .74, 10, (.35, .85)); veste("veu", "veu", np.tile(us, (76, 1)), np.linspace(0, 1, 76)[:, None] * fim * (NL - 1), .009, [veu, tun, san], 0, 1, 0, pinta_=lambda u, q: 2 if mv(u / (NC - 1), q / (NL - 1)) else 0)
# ---------------------------------------------------------------- saia do vestido: painéis soltos (num anel fechado a coxa levanta o pano inteiro), pontas em bico
def coxas(p): k = float(1 - suave(.74, .95, p[2])) * .74; s = float(suave(-.07, .07, p[0])); return {"pelvis": 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
N = 9; NL, NC = 9, 4; US = np.linspace(0, NC - 1, 25)
for camada, (comp, larg, r0, fo, m_) in enumerate(((.50, 30., .0, .014, tun), (.40, 24., .012, .028, veu))):
    for i in range(N):
        g0 = -90 + 360 * (i + .5 * camada) / N; nome = ("saia_%d" if camada == 0 else "petala_%d") % i; k = comp * (1.12 if abs((g0 + 450) % 360 - 180) < 70 else .92) * rg.uniform(.94, 1.06); mp = respingo(40 + i + 20 * camada, .82 if camada == 0 else .90, 2, (.5, 1.2))
        G = [[elipse(g0 + larg * x, .975 - k * q, .172 + r0 + .070 * q, .138 + r0 + .078 * q, -.030) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]; pano(nome, G, "pelvis", coxas, [1, .45, .14, .04, .01, 0, 0, 0, 0], folga=fo, vento=.75, bate=("tronco", "pernas"), peso=1.5, dobra=.10, dentro=.25)
        x = np.abs(US - (NC - 1) / 2) / ((NC - 1) / 2); veste(nome, nome, np.tile(US, (42, 1)), np.linspace(0, 1, 42)[:, None] * (1 - .24 * x ** 1.5 - .04 * np.abs(np.sin(US * 5 + i))) * (NL - 1), .008, [m_, san], 0, 0, 0, pinta_=lambda u, q, mp=mp: int(mp(u / (NC - 1), q / (NL - 1))))
# ---------------------------------------------------------------- braços: manga curta drapeada, faixas no antebraço e fitas compridas que voam
for s, l in ((1, "l"), (-1, "r")):
    u_, a_ = "upperarm_" + l, "lowerarm_" + l; G, c_ = membro(C.corpo, u_, .16, .92, -180, 180, .020, 25, 6, V(s, 0, .4), [.9, 1.1, 1.3, 1.4, 1.6, 1.9]); peca("manga" + l, fora_de(lisa(G, 3, True), c_, .009), tun, pele_de("Corpo", mistura=({u_: 1.}, .6)), True)
    for i, x in enumerate((.36, .47, .58, .69, .80, .91)): anel_perna("atadura%d%s" % (i, l), a_, x, x + .095, .007 + .002 * (i % 2), san if (i, l) in ((3, "r"), (4, "l")) else veu)
    A0 = h(a_); dv = un(t(a_) - A0); NL, NC = 15, 3; US = np.linspace(0, NC - 1, 21); x = np.abs(US - 1)
    for j, (s0, larg, c, ab) in enumerate(((.03, .125, 1.02, .030), (.30, .100, .78, .070))):      # faixa costurada ao longo do antebraço: pano de verdade, larga e quase até o chão
        nome = "fita_%d%s" % (j, l); p0 = A0 + dv * s0 * np.linalg.norm(t(a_) - A0); G = [[p0 + dv * larg * (u if q == 0 else .5 + (u - .5) * (1 + .25 * q)) * (1 - .35 * q) + V(0, 0, 0) + V(s * ab * q, .030 + .20 * q + .012 * math.sin(q * 9 + j), -.018 - c * q) for u in (0, .5, 1)] for q in np.linspace(0, 1, NL)]
        pano(nome, G, a_, lambda p, a_=a_: {a_: 1.}, [1, .40, .06, .012, .003] + [0] * (NL - 5), folga=.020, vento=1.7, bate=("tronco", "pernas"), peso=.80, dobra=.12, dentro=.30, inercia=.45); mf = respingo(70 + j + 5 * (l == "r"), .64, 2, (.4, .8))
        veste(nome, nome, np.tile(US, (64, 1)), np.linspace(0, 1, 64)[:, None] * (1 - .085 * (1 - x) - .02 * np.abs(np.sin(US * 7 + j))) * (NL - 1), .008, [veu, san], 0, 0, 0, pinta_=lambda u, q, mf=mf, NL=NL: int(mf(u / 2, q / (NL - 1))))
    anel_perna("punho_f" + l, a_, .02, .16, .014, veu)
# ---------------------------------------------------------------- pernas: perneira clara, faixas de pano e bota de couro
for l in "lr": casca("bota" + l, "Corpo", lambda P, o, l=l: np.isin(o, ["foot_" + l, "ball_" + l]) | ((o == "calf_" + l) & (P[:, 2] < .255)), .008, cou, apara=12)
bota(cou, esc, cob, .27); BT = bvh("Corpo", "botal", "botar")
for l in "lr":
    ca = "calf_" + l
    for i, x in enumerate((.42, .52, .62, .72, .82)): anel_perna("tira_b%d%s" % (i, l), ca, x, x + .055, .009 + .002 * (i % 2), veu if i % 2 == 0 else tun, BT)
    anel_perna("cano" + l, ca, .34, .41, .012, cou, BT); placa_membro("joelho" + l, ca, -.10, .14, -66, 66, .009, [tun, ves], esp=.010, perfil=[.5, 1.2, 1.6, 1.6, 1.2, .6], solto={ca: .55, "thigh_" + l: .45})
# ---------------------------------------------------------------- cajado: passa pelo meio da palma fechada; a outra mão é a que chama os ancestrais e fica entreaberta
pega("l", ESC, (22, 58, 92)); pc, la, fr, pa = pega("r", ESC, (48, 128, 192)); o = D["Cajado"]; P = pts(o); c = P.mean(0); d = np.linalg.svd(P - c, full_matrices=False)[2][0]; d = d * (1 if d @ la > 0 else -1); osso_arma(c, "hand_r", "i_cajado"); empunha("r", "i_cajado", c, d, pc, fr, pa); o.vertex_groups.clear(); g = o.vertex_groups.new(name="i_cajado"); g.add(list(range(len(P))), 1., "REPLACE")
M.cfg.update({"raios": {"quadril": (.128, .128), "barriga": (.118, .125), "peito": (.135, .104), "thigh_": (.108, .080), "calf_": (.076, .066), "foot_": (.062, .052), "upperarm_": (.062, .056), "lowerarm_": (.056, .050)}, "vento": {"intro": [0, 1.8, .4], "victory": [0, 1.8, .4], "idle": [0, .8, 0]}}); perfil(.012); salva(sai)
