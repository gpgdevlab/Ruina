"""O PORTEIRO CELESTE, chefe de Aureon. Corpo de pedra clara com quíton de marfim, capa azul do céu e, no lugar da cabeça, os três arcos de ORYND um atrás do outro; no fundo deles, o céu de outro lugar.
Na mão, a chave: haste de ouro com três argolas em arco no pé e o palhetão na ponta. É o palhetão que bate.
Corpo do Thor, bem mais fino e 10% maior. uso: python porteiro.py <thor.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; TAM = 1.10; ESC = 1.16; abre(ent, "porteiro"); rg = np.random.default_rng(3)
FICA = ("Corpo", "cabeca", "botal", "botar"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in FICA], exceto=FICA)
OMBRO = .026
BRACO = ("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")
bpy.context.view_layer.objects.active = M.arm; M.arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
for b in M.arm.data.edit_bones:
    if b.name.split("_")[0] in BRACO: b.use_connect = False
def filhos(b): return [b] + [y for x in b.children for y in filhos(x)]
for l, s_ in (("l", 1), ("r", -1)):
    cl = M.arm.data.edit_bones["clavicle_" + l]; X_o = [(b, b.head.copy(), b.tail.copy()) for b in filhos(cl) if b != cl]
    for b, a_, c_ in X_o: b.head = a_ - Vector((s_ * OMBRO, 0, 0)); b.tail = c_ - Vector((s_ * OMBRO, 0, 0))
bpy.ops.object.mode_set(mode="OBJECT")
o = D["Corpo"]; nm, W = matriz_pesos(o); P = pts(o); dl = np.array([1. if g.endswith(("_l", "_r")) and g.split("_")[0] in BRACO else .5 if g.startswith("clavicle") else 0. for g in nm]); P[:, 0] -= np.sign(P[:, 0]) * OMBRO * (W @ dl); o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()
do_ = np.array(nm)[W.argmax(1)]; alisa("Corpo", lambda P: np.array([1. if x[:5] == "spine" or x[:4] == "clav" or x == "pelvis" else .5 if x[:5] in ("upper", "thigh") else .0 for x in do_]), 22, .5)
alisa("Corpo", lambda P: ((P[:, 1] < -.04) & (P[:, 2] > 1.12) & (P[:, 2] < 1.46) & (np.abs(P[:, 0]) < .16)).astype(float), 50, .5)
for n in ("Corpo", "botal", "botar"): afina(n, {"upperarm": .68, "lowerarm": .76, "spine_03": .82, "spine_02": .82, "spine_01": .82, "pelvis": .74, "thigh": .70, "calf": .76, "clavicle": .82, "foot": .84, "ball": .84})
# tudo 10% maior, osso e malha juntos: daqui em diante as medidas já são as do tamanho final
bpy.context.view_layer.objects.active = M.arm; bpy.ops.object.mode_set(mode="EDIT"); X_o = [(b, b.head * TAM, b.tail * TAM) for b in M.arm.data.edit_bones]
for b, a_, c_ in X_o: b.use_connect = False
for b, a_, c_ in X_o: b.head = a_; b.tail = c_
bpy.ops.object.mode_set(mode="OBJECT")
for n in FICA: P = pts(n) * TAM; D[n].data.vertices.foreach_set("co", P.astype(np.float32).ravel()); D[n].data.update()
Z = lambda z: z * TAM
ped = mat("pedra", (.62, .64, .76)); ped2 = mat("pedra_e", (.36, .37, .52)); mar = mat("marfim", (.92, .87, .76)); mar2 = mat("marfim_e", (.66, .58, .56)); laz = mat("lazuli", (.12, .26, .62)); laz2 = mat("lazuli_e", (.05, .11, .34)); our = mat("ouro", (.86, .64, .24)); our2 = mat("ouro_e", (.46, .30, .14)); oure = mat("ouro_c", (1., .86, .50))
ceu = mat("ceu", (.40, .78, 1.), 1.2); ceu2 = mat("ceu_c", (.75, .95, 1.), 1.4); nuv = mat("nuvem", (1., 1., 1.), 1.6); esc = mat("escuro", (.03, .03, .12)); sol = mat("sola", (.18, .10, .08))
W_ = matriz_pesos(D["Corpo"]); dono = np.array(W_[0])[W_[1].argmax(1)]; C.corpo = BC = bvh("Corpo"); C.tr = so_tronco("Corpo"); PT = pele_de("Corpo"); PC = pts("Corpo")
D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons)); pinta("Corpo", [ped], lambda c, d: 0)
# ---------------------------------------------------------------- quíton: corpo de marfim sem mangas, e a barra comprida como pano, com uma fileira de arcos azuis na beira
casca("quiton", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r"]) & (P[:, 2] > Z(.95)) & (np.abs(P[:, 0]) < Z(.185)), .016, mar, apara=16)
C.tr = so_tronco("Corpo", "quiton")
def ata(nome, pares, e, r, m, ach=.45): peca(nome, tubo([tronco(g_, z, e) for g_, z in pares], [r], 6, ach), m, PT, True)
for i, g0 in enumerate((-128, -112, -80, -64, -50)): ata("prega%d" % i, ((g0, Z(1.44)), (g0 + (-90 - g0) * .10, Z(1.32)), (g0 + (-90 - g0) * .24, Z(1.20)), (g0 + (-90 - g0) * .32, Z(1.09))), .003, .0085, mar2, .7)
def COX(p): k = float(suave(Z(1.0), Z(.62), p[2])) * .70; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
def barrado(NLf, larg=16 / 18):
    def f(u, q):
        y = (NLf - 1 - .34 - q) / 1.02; x = (u / larg) % 1 - .5      # y: 0 embaixo, 1 no alto da faixa
        if q > NLf - 1 - .30 or 1.10 < y < 1.28: return 2
        if 0 <= y <= 1.10: return 3 if abs(x) < .30 and (y < .55 or (x / .30) ** 2 + ((y - .55) / .42) ** 2 < 1) else 2 if abs(x) < .43 and (y < .55 or (x / .43) ** 2 + ((y - .55) / .55) ** 2 < 1) else 0
        return 1 if abs((u * 1.5) % 1 - .5) > .37 else 0
    return f
for nome, g0, g1, r0 in (("saia_l", -104, 112, 0.), ("saia_r", -62, -288, .012)):      # duas abas que se cruzam atrás e na frente, para a perna passar. Com o esqueleto parado as pernas abrem: a saia tem de nascer por fora delas, senão vira do avesso
    NL2, NC2 = 10, 10; G = [[elipse(g_, Z(1.025) - Z(.875) * q, I(q, [0, .1, .4, .6, .8, 1], [.160, .245, .262, .285, .330, .345]) + r0, I(q, [0, .1, .4, .6, .8, 1], [.135, .170, .180, .190, .210, .225]) + r0, -.020) for g_ in np.linspace(g0, g1, NC2)] for q in np.linspace(0, 1, NL2)]
    pano(nome, G, "pelvis", COX, [1, .55, .16, .05, .015, .006, .003, 0, 0, 0], folga=.016 + r0, vento=.30, bate=("tronco", "pernas"), peso=2.4, dobra=.14, dentro=.25, inercia=.14, macio=True); us = np.linspace(0, NC2 - 1, 127)
    veste(nome, nome, np.tile(us, (76, 1)), np.tile(np.linspace(0, NL2 - 1, 76)[:, None], (1, 127)), .010, [mar, mar2, our, laz, laz2], 0, 4, 2, desloca=.003, pinta_=barrado(NL2, .90))
# ---------------------------------------------------------------- capa azul, presa nos dois ombros, e a faixa dela que atravessa o peito
NL, NC = 9, 9; ZC = Z(1.485); G = [[V((.190 + .070 * q) * math.cos(math.radians(g_)), .000 + (.128 + .125 * q) * math.sin(math.radians(g_)), ZC - .030 * abs(math.cos(math.radians(g_))) - Z(1.02) * q) for g_ in np.linspace(14, 166, NC)] for q in np.linspace(0, 1, NL)]
pano("capa", G, "spine_03", lambda p: (lambda k: {"spine_03": 1 - k, "pelvis": k})(float(suave(Z(1.25), Z(.90), p[2])) * .6), [1, .50, .10, .03, .010, .004, 0, 0, 0], folga=.028, vento=.7, bate=("tronco", "pernas", "bracos"), peso=1.8, dobra=.12, dentro=.25, inercia=.20, macio=True); us = np.linspace(0, NC - 1, 65)
veste("capa", "capa", np.tile(us, (48, 1)), np.tile(np.linspace(0, NL - 1, 48)[:, None], (1, 65)), .010, [laz, laz2, our], 0, 1, 2, desloca=.004, pinta_=lambda u, q: 2 if q > NL - 1 - .26 or min(u, NC - 1 - u) < .20 else 1 if abs((u * .9) % 1 - .5) > .40 else 0)
DG = un(V(-.62, 0, .78)); casca("faixa_d", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r"]) & (P[:, 2] > Z(1.0)) & (P[:, 2] < Z(1.50)) & (np.abs(P[:, 0]) < Z(.18)) & (np.abs((P - V(-.02, 0, Z(1.27))) @ np.array([-DG[2], 0, DG[0]])) < .062), .027, laz, apara=16)
for s in (-1, 1):
    for l_, a_ in ((1, .072),): ata("dobra%d" % s, [(g_, Z(1.27) + x * .78 + s * a_ * .55) for g_, x in ((-30, -.26), (-52, -.19), (-72, -.10), (-92, .0), (-114, .11), (-132, .20))], .030, .0085, our if s > 0 else laz2)
for l, g_ in (("l", -28), ("r", -152)): b_ = base_local(g_, Z(1.475), .030); peca("broche" + l, [(*torno(b_[0], b_[1] if abs(b_[1] @ V(0, 1, .3)) > .5 else b_[3], [(-.012, .034), (.004, .040), (.012, .030), (.016, .004)], 14), 0)], our, "spine_03", True)
CIN = {"pelvis": .5, "spine_01": .5}; AN = np.linspace(-180, 180, 41); peca("cinto", fora_de(np.array([[tronco(g_, z, .014) for g_ in AN] for z in np.linspace(Z(1.075), Z(1.010), 4)]), V(0, -.03, Z(1.03)), .012), our, CIN, True)
peca("cinto_b", [tubo([tronco(g_, z, .025) for g_ in AN], [.0065], 6, .8) for z in (Z(1.077), Z(1.008))], our2, CIN, True)
# ---------------------------------------------------------------- braços de pedra, com braçadeira e punho de ouro
for l in "lr":
    anel_perna("arma_%s" % l, "upperarm_" + l, .46, .58, .009, our); G_, c_ = membro(BC, "lowerarm_" + l, .42, .93, -180, 180, 1., 25, 6, perfil=[.016, .013, .012, .011, .011, .013]); peca("braceira" + l, fora_de(G_, c_, .009), our, "lowerarm_" + l, True)
    for k in (0, 2, 5): peca("aro%d%s" % (k, l), tubo(G_[k], [.0085], 6, .9), our2 if k == 2 else oure, "lowerarm_" + l, True)
# ---------------------------------------------------------------- os três arcos: cada um é porta do seguinte. O de fora é o maior; no fundo do de dentro, o céu
apaga("Corpo", np.isin(dono, ["head", "neck_01"]) & (PC[:, 2] > Z(1.60)) | (np.isin(dono, ["foot_l", "foot_r", "ball_l", "ball_r"]) & (PC[:, 2] < Z(.16)))); tira("cabeca")
nf = un(V(-.80, -.60, 0)); lf = np.cross(Z_, nf); PE = V(0, -.034, Z(1.568)); HD = "head"
A_ = lambda x, z, y=0.: PE + lf * x + Z_ * z + nf * y      # x para o lado, z para cima, y para a frente do arco
peca("gola", [(*torno(V(0, -.030, Z(1.470)), Z_, [(0, .112), (.012, .118), (.030, .100), (.046, .074), (.080, .062)], 20), 0), (*torno(V(0, -.030, Z(1.470)), Z_, [(.026, .100), (.036, .106), (.046, .092)], 20), 1)], [our, our2], {"spine_03": .5, "neck_01": .5}, True)
peca("soleira", [(*caixa(A_(0, .006, .012), (lf, nf, Z_), (.205, .125, .020), .2), 0), (*caixa(A_(0, .036, .006), (lf, nf, Z_), (.182, .108, .013), .2), 1)], [our, oure], HD)
def arco(R, r, h0, y, d, k):
    """porta em arco: R raio de fora, r de dentro, h0 onde o arco começa, d meia fundura, k material. Vão liso, capitel e a pedra do alto"""
    m, e = (R + r) / 2, (R - r) / 2; C_ = [(s_ * m, z) for s_, z in ((-1, .046), (-1, h0))] + [(-m * math.cos(f), h0 + m * math.sin(f)) for f in np.linspace(0, math.pi, 17)[1:-1]] + [(m, h0), (m, .046)]; n = len(C_); P_ = []
    for i_, (x, z) in enumerate(C_):
        nx, nz = (x / m, 0.) if z <= h0 else (x / m, (z - h0) / m); P_ += [A_(x + nx * a * e, z + nz * a * e, y + b * d) for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    F_ = [(4 * i_ + a, 4 * i_ + (a + 1) % 4, 4 * i_ + 4 + (a + 1) % 4, 4 * i_ + 4 + a) for i_ in range(n - 1) for a in range(4)] + [(0, 3, 2, 1), tuple(4 * n - 4 + a for a in range(4))]
    H = [(np.array(P_), F_, k)]; bl = lambda x, z, ex, ez, g: H.append((*caixa(A_(x, z, y), (lf, Z_, nf), (ex, ez, d + g), .15), 2))
    for s_ in (1, -1): bl(s_ * m, h0, e + .008, .010, .008); bl(s_ * m, .056, e + .008, .010, .008)
    bl(0, h0 + m + .008, .020, e + .012, .010); return H
for nome, a in (("arco_a", (.182, .146, .240, .056, .024, 0)), ("arco_b", (.132, .104, .222, .006, .020, 1)), ("arco_c", (.092, .070, .200, -.040, .018, 0))): peca(nome, arco(*a), [our, mar, oure], HD)
# o escuro entre um arco e o outro: é o que separa os três de longe
def anel_f(R, r, h0, y): f = np.linspace(0, math.pi, 13); L = [(-R, .046)] + [(-R * math.cos(a), h0 + R * math.sin(a)) for a in f] + [(R, .046)]; K_ = [(-r, .046)] + [(-r * math.cos(a), h0 + r * math.sin(a)) for a in f] + [(r, .046)]; n = len(L); return np.array([A_(x, z, y) for x, z in L + K_]), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], 0
peca("vaos", [anel_f(.150, .100, .236, .000), anel_f(.108, .066, .218, -.036)], laz2, HD)
def tampa(r, h0, y, m, z0=.046): G_ = [A_(-r, z0, y), A_(r, z0, y)] + [A_(r * math.cos(f), h0 + r * math.sin(f), y) for f in np.linspace(0, math.pi, 13)]; return (np.array(G_), [tuple(range(len(G_)))], m)
peca("ceu", [tampa(.076, .200, -.044, 0), (*tampa(.076, .200, -.045, 0)[:2], 0)], ceu, HD)
peca("ceu_b", [(np.array([A_(x, z, -.040) for x, z in ((-.070, .050), (.070, .050), (.070, .118), (.030, .106), (-.020, .124), (-.070, .108))]), [tuple(range(6))], 0), (np.array([A_(x, z, -.038) for x, z in ((-.070, .050), (.070, .050), (.070, .078), (.036, .090), (.004, .074), (-.034, .088), (-.070, .072))]), [tuple(range(7))], 1), (*bola(A_(.018, .188, -.040), (.017, .017, .017), 10, 7), 1)], [ceu2, nuv], HD)
peca("fundo", [(*caixa(A_(0, .130, -.066), (lf, nf, Z_), (.105, .010, .090), .1), 0), (*bola(A_(0, .215, -.066), (.105, .010, .105), 16, 8, (lf, nf, Z_)), 0)], laz2, HD)
# ---------------------------------------------------------------- pés: sandália fechada de ouro escuro, sola grossa
for l in "lr":
    n = "bota" + l; D[n].data.materials.clear(); D[n].data.materials.append(our2); D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons)); b0 = h("ball_" + l) * [1, 1, 0]; f_ = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_)
    PB = pts(D[n]); PB = PB[PB[:, 2] < .055]; yb = (PB - b0) @ f_; y0b, y1b = yb.min(), yb.max(); q = lambda x, y, z: b0 + e_ * x + f_ * y + V(0, 0, z)
    for nome, ossinho, y0, y1, w0, w1 in (("sola_f", "ball_" + l, -.033, y1b + .004, .048, .040), ("sola_t", "foot_" + l, y0b - .004, -.024, .040, .048)):
        ys = np.linspace(y0, y1, 7); L_ = I(ys, [y0, (y0 + y1) / 2, y1], [w0 * .86, max(w0, w1), w1 * .72]); PP = [q(s * w, y, z) for z in (.006, -.036) for s, seq in ((1, zip(ys, L_)), (-1, list(zip(ys, L_))[::-1])) for y, w in seq]; m = 14
        peca(nome + l, (np.array(PP), [(i, (i + 1) % m, m + (i + 1) % m, m + i)[::-1] for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))[::-1]]), sol, ossinho)
    alisa(n, lambda P, l=l: suave(.11, .055, P[:, 2]) * suave(-.033, .022, (P - b0) @ f_), 40, .5); PB = pts(D[n]); PB = PB[(PB[:, 2] < .10) & ((PB - b0) @ f_ > -.022)]; lg = np.abs((PB - b0) @ e_).max(); cx_ = ((PB - b0) @ e_).max() + ((PB - b0) @ e_).min()
    peca("biqueira" + l, [(*bola(b0 + e_ * cx_ / 2 + f_ * (y1b * .14) + V(0, 0, .026), (lg * 1.04, y1b * .97, .050), 14, 9, (e_, f_, Z_)), 0)], our, "ball_" + l, True); BT = bvh("Corpo", n)
    for k, s in enumerate((.62, .80)): anel_perna("tira%d%s" % (k, l), "calf_" + l, s, s + .07, .010, our, BT)
# ---------------------------------------------------------------- a chave
pega("l", ESC, (42, 125, 190)); pc, la, fr, pa = pega("r", ESC, (42, 125, 190)); o0 = h("hand_r"); osso_arma(o0 + (pc - o0) / ESC, "hand_r", "lanca"); c0 = pc + solta("lanca", "r"); d = la; e1 = un(np.cross(d, pa)); e2 = np.cross(d, e1); q = lambda x, a=0., b=0.: c0 + d * x + e1 * a + e2 * b
CABO, PONTA = -.92, .84; an = lambda x, r, m, g=.010: (*torno(q(x), d, [(-g - .004, r * .74), (-g, r), (g, r), (g + .004, r * .74)], 12), m); pt = [(*tubo([q(x) for x in np.linspace(CABO + .02, PONTA, 9)], [.0195], 10), 0)]
pt += [an(-.40, .032, 2), an(.17, .030, 2), an(.47, .032, 2), an(.505, .026, 1), an(PONTA - .004, .031, 2, .016)] + [an(x, .0235, 1, .007) for x in np.arange(-.30, .10, .040)]
SE = -1      # lado do palhetão: para a frente quando ela desce
def lamina(L, m, g): n = len(L); Q_ = [q(x, SE * a, s * g) for s in (1, -1) for x, a in L]; pt.append((np.array(Q_), [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], m))
for x0, x1, a1 in ((.560, .616, .205), (.650, .706, .168), (.740, .820, .220)): lamina([(x0, .010), (x1, .010), (x1, a1 - .012), (x1 - .012, a1), (x0 + .012, a1), (x0, a1 - .012)], 0, .022)      # três dentes
lamina([(.555, .010), (.825, .010), (.825, .085), (.555, .085)], 1, .017); lamina([(.555, .080), (.825, .080), (.825, .098), (.555, .098)], 2, .024)
for k, (x, a, r) in enumerate(((CABO - .085, 0., .072), (CABO - .030, -.088, .056), (CABO - .030, .088, .056))): f = np.linspace(0, 2 * math.pi, 25); pt.append((*tubo([q(x + r * math.cos(w), a + r * math.sin(w)) for w in f], [.0175 if k == 0 else .0150], 7, .9), 0 if k == 0 else 1))      # o pé da chave: três argolas
pt += [an(CABO + .005, .036, 2, .014), an(-.66, .030, 2)]; peca("lanca", pt, [our, our2, oure], "lanca"); osso_arma(q(.69, SE * .11), "lanca", "arma"); osso_arma(q(CABO - .06), "lanca", "arma_b")
M.cfg["lanca"] = dict(o=o0.tolist(), pc=pc.tolist(), la=la.tolist(), fr=fr.tolist(), pa=pa.tolist(), cabo=CABO - .16, ponta=PONTA); aparece("lanca", menos={"passinho": [0, 999]})
o1 = h("hand_l"); pl, ll, fl, pp = pega("l", ESC, (42, 125, 190)); M.cfg["lanca_l"] = dict(o=o1.tolist(), pc=pl.tolist(), la=ll.tolist(), fr=fl.tolist(), pa=pp.tolist())
M.cfg.update({"volta_em": {"getup": 3}, "solta_da_mao": ["saia_l", "saia_r"], "raios": {"quadril": (.132, .122), "barriga": (.134, .130), "peito": (.158, .126), "thigh_": (.100, .084), "calf_": (.092, .080), "foot_": (.078, .066), "upperarm_": (.080, .074), "lowerarm_": (.078, .072)}, "vento": {"idle": [0, 1.0, .15], "victory": [0, 1.2, .2], "intro": [0, 1.4, .3]}}); salva(sai)      # solta_da_mao: a chave não empurra a saia (empurrada, ela virava do avesso)
