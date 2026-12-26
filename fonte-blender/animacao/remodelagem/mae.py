"""A MÃE DAS MIL FACES, chefe de Selvara. Corpo de gente feito de casca de árvore, saia de folhas e, no lugar do rosto, uma máscara. Seis braços de raiz saem das costas e seguram as outras.
Três máscaras são de luta (LUTA): a lisa, a comprida e a de um olho só. A que está no rosto falta na mão da raiz, que fica vazia.
Corpo do Thor, bem mais fino. uso: python mae.py <thor.blend> <saida.blend> [rosto=0|1|2]
As raízes têm ossos próprios (raiz<braço>_<1..4> e raiz<braço>_m, a máscara): quem mexe nelas é mae_raizes.py."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
from mae_mascaras import *
ent, sai = sys.argv[1:3]; ROSTO = int((sys.argv[3:] or ["rosto=0"])[0].split("=")[1]); TAM = 1.05; abre(ent, "mae"); rg = np.random.default_rng(7)
FICA = ("Corpo", "cabeca", "botal", "botar"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in FICA], exceto=FICA)
OMBRO = .030; BRACO = ("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")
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
for n in ("Corpo", "botal", "botar"): afina(n, {"upperarm": .56, "lowerarm": .66, "spine_03": .74, "spine_02": .68, "spine_01": .66, "pelvis": .66, "thigh": .58, "calf": .66, "clavicle": .74, "foot": .82, "ball": .84})
bpy.context.view_layer.objects.active = M.arm; bpy.ops.object.mode_set(mode="EDIT"); X_o = [(b, b.head * TAM, b.tail * TAM) for b in M.arm.data.edit_bones]
for b, a_, c_ in X_o: b.use_connect = False
for b, a_, c_ in X_o: b.head = a_; b.tail = c_
bpy.ops.object.mode_set(mode="OBJECT")
for n in FICA: P = pts(n) * TAM; D[n].data.vertices.foreach_set("co", P.astype(np.float32).ravel()); D[n].data.update()
Z = lambda z: z * TAM
cas = mat("casca", (.41, .36, .29)); cas2 = mat("casca_e", (.17, .13, .17)); fol = mat("folha", (.33, .53, .29)); fol2 = mat("folha_e", (.12, .28, .21)); fol3 = mat("folha_c", (.59, .72, .38)); car = mat("carne", (.67, .35, .39)); oss = mat("osso", (.87, .80, .67)); ov = mat("osso_v", (.59, .74, .56)); orr = mat("osso_r", (.84, .53, .40)); esc = mat("escuro", (.05, .04, .10)); sei = mat("seiva", (1., .84, .43), 1.2)
MATS = [oss, ov, orr, esc, sei, cas]
W_ = matriz_pesos(D["Corpo"]); dono = np.array(W_[0])[W_[1].argmax(1)]; C.corpo = BC = bvh("Corpo"); C.tr = so_tronco("Corpo"); PC = pts("Corpo")
def ruido(P, sem, f): r = np.random.default_rng(sem); K = r.normal(0, 1, (7, 3)) * f; return np.sin(np.asarray(P) @ K.T + r.uniform(0, 6.28, 7)).sum(-1) / 7
# ---------------------------------------------------------------- pele de casca: sulcos compridos, na direção do galho
D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons)); pinta("Corpo", [cas, cas2], lambda c, d: 0 if d[:4] in MAO else int(ruido(c, 3, np.array([30., 30., 5.])) < -.30 or (d[:5] == "spine" and abs(c[0]) < .020 and c[1] < 0 and c[2] < Z(1.40))))
for l in "lr":      # nós na madeira: ombro, cotovelo e joelho
    for b, r in (("upperarm_" + l, .052), ("lowerarm_" + l, .040), ("calf_" + l, .056)): peca("no_" + b, [(*bola(h(b), (r, r, r * .9), 9, 6), 0)], cas, {b: .5, M.arm.data.bones[b].parent.name: .5}, True)
    for f in ("index", "middle", "ring", "pinky"):      # a ponta do dedo é ponta de raiz
        b = "%s_03_%s" % (f, l); d_ = un(t(b) - h(b)); peca("unha_" + b, tubo([h(b) - d_ * .004, h(b) * .4 + t(b) * .6, t(b) + d_ * .030], [.0105, .0095, .002], 6), cas2, b, True)
# ---------------------------------------------------------------- saia de folhas: duas abas que se cruzam, com a barra em pontas e línguas de casca por cima
def COX(p): k = float(suave(Z(1.0), Z(.62), p[2])) * .70; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
def folhagem(NLf, sem):
    lg = np.random.default_rng(sem).uniform(.30, .62, 40)
    def f(u, q):
        k = int(u * 1.7); x = abs((u * 1.7) % 1 - .5) * 2; y = q / (NLf - 1)
        if y < lg[k] and x < .62 * (1 - (y / lg[k]) ** 2): return 3      # língua de casca que desce da cintura
        v = u * .85 + .5; x = abs(v % 1 - .5) * 2; return 2 if y > .955 else 1 if x > .86 or abs(x - .02) < .05 and y > .3 or y < .06 else 0
    return f
for nome, g0, g1, r0, sem in (("saia_l", -104, 112, 0., 1), ("saia_r", -62, -288, .012, 2)):
    NL2, NC2 = 10, 10; comp = lambda g_: .80 + .055 * math.sin(math.radians(g_) * 5 + sem) - .10 * math.exp(-((g_ + 85) / 22) ** 2); G = [[elipse(g_, Z(1.055) - Z(comp(g_)) * q, I(q, [0, .1, .4, .6, .8, 1], [.128, .200, .232, .258, .292, .306]) + r0, I(q, [0, .1, .4, .6, .8, 1], [.112, .140, .160, .175, .195, .208]) + r0, -.020) for g_ in np.linspace(g0, g1, NC2)] for q in np.linspace(0, 1, NL2)]
    pano(nome, G, "pelvis", COX, [1, .55, .16, .05, .015, .006, .003, 0, 0, 0], folga=.016 + r0, vento=.35, bate=("tronco", "pernas"), peso=2.0, dobra=.12, dentro=.25, inercia=.16, macio=True); us = np.linspace(0, NC2 - 1, 110)
    veste(nome, nome, np.tile(us, (70, 1)), np.tile(np.linspace(0, NL2 - 1, 70)[:, None], (1, 110)), .010, [fol, fol2, fol3, cas2], 0, 1, 2, desloca=.003, pinta_=folhagem(NL2, sem))
CIN = {"pelvis": .5, "spine_01": .5}; AN = np.linspace(-180, 180, 41); H = []      # cipó torcido na cintura
for k in range(2): H.append((*tubo([tronco(g_, Z(1.055) + .016 * math.sin(math.radians(g_) * 5 + k * math.pi), .016 + .008 * math.cos(math.radians(g_) * 5 + k * math.pi)) for g_ in AN], [.013], 6), k))
peca("cipo", H, [cas, fol2], CIN, True)
# ---------------------------------------------------------------- máscaras
# ---------------------------------------------------------------- cabeça: carne sem rosto, e a máscara virada um pouco para a câmera
apaga("Corpo", np.isin(dono, ["head", "neck_01"]) & (PC[:, 2] > Z(1.52)) | (np.isin(dono, ["foot_l", "foot_r", "ball_l", "ball_r"]) & (PC[:, 2] < Z(.16)))); tira("cabeca"); HC = V(0, -.055, Z(1.655)); NF = un(V(-.62, -.78, .02))
peca("pescoco", [(*tubo([V(0, -.018, Z(1.44)), V(0, -.026, Z(1.52)), V(0, -.040, Z(1.60))], [.070, .054, .048], 12), 0)] + [(*tubo([V(x * .056, .0 - .018 + y * .05, Z(1.45)), V(x * .046, -.026 + y * .044, Z(1.53)), V(x * .036, -.045 + y * .044, Z(1.60))], [.014, .012, .008], 5), 1) for x, y in ((1, -.4), (-1, -.4), (.2, -1), (-.8, .7), (.8, .7))], [cas, cas2], lambda p: (lambda k: {"spine_03": 1 - k, "neck_01": k})(float(suave(Z(1.44), Z(1.53), p[2]))), True)
peca("cranio", [(*bola(HC, (.098, .116, .134), 16, 11), 0)] + [(*tubo([HC + V(x * .094, .02, -.02 - .02 * abs(k)), HC + V(x * .070, .085, .035 * k), HC + V(x * .012, .118, .055 * k)], [.012, .013, .008], 5), 1) for x in (1, -1) for k in (-1, 0, 1)], [car, cas2], "head", True)
peca("rosto", mascara(HC + NF * .060 + V(0, 0, .004), NF, .345, *LUTA[ROSTO]), MATS, "head", True)
# ---------------------------------------------------------------- pés de raiz: três dedos grossos
for l in "lr":
    n = "bota" + l; D[n].data.materials.clear(); D[n].data.materials.append(cas); D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons)); b0 = h("ball_" + l) * [1, 1, 0]; f_ = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_); alisa(n, lambda P: P[:, 2] < .30, 14, .5)
    PB = pts(D[n]); PB = PB[PB[:, 2] < .08]; y1 = ((PB - b0) @ f_).max(); cx = (((PB - b0) @ e_).max() + ((PB - b0) @ e_).min()) / 2
    peca("dedos" + l, [(*tubo([b0 + e_ * (cx + x * .020) - f_ * .030 + V(0, 0, .034), b0 + e_ * (cx + x * .034) + f_ * (y1 * .45) + V(0, 0, .030), b0 + e_ * (cx + x * .046) + f_ * (y1 + .026) + V(0, 0, .012)], [.026, .024, .009], 7), 0) for x in (-1, 0, 1)], cas, "ball_" + l, True)
    for k, s in enumerate((.50, .74)): peca("cipo_p%d%s" % (k, l), tubo(membro(BC, "calf_" + l, s, s + .10, -180, 180, .006, 25, 2)[0].mean(0) + V(0, 0, 1) * (.030 * np.sin(np.linspace(0, 2 * math.pi, 25)))[:, None], [.010], 5), fol2, "calf_" + l, True)
# ---------------------------------------------------------------- seis braços de raiz. R: onde fica cada máscara com o corpo parado; TP: tipo e cor
R = [(.60, .34, 1.06), (-.60, .56, 1.12), (.40, .64, 1.74), (-.46, .74, 1.60), (.18, .32, 2.30), (-.22, .56, 2.14)]; TP = [LUTA[0], (2, "osso_r"), (4, "osso"), LUTA[2], (2, "osso"), LUTA[1]]; FORA = {0: 0, 1: 5, 2: 3}[ROSTO]; FM = un(V(-1., -.62, 0)); NJ = 4; JU = []
for (x, y, z) in R: a = V(x * .13, .105, Z(1.36) + (z - 1.6) * .06); JU.append(cubica(a, a + V(x * .30, .20, -.02), V(x * 1.05, y * .95 + .10, z - .36), V(x, y + .03, z - .05), NJ + 1))
bpy.context.view_layer.objects.active = M.arm; bpy.ops.object.mode_set(mode="EDIT"); EB = M.arm.data.edit_bones
for i, J in enumerate(JU):
    pai = EB["spine_03"]
    for k in range(NJ): b = EB.new("raiz%d_%d" % (i, k + 1)); b.head, b.tail = J[k], J[k + 1]; b.parent = pai; b.use_connect = False; pai = b
    b = EB.new("raiz%d_m" % i); b.head, b.tail = J[-1], J[-1] + V(0, 0, .12); b.parent = pai; b.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
for i, (J, r_) in enumerate(zip(JU, R)):
    u = np.linspace(0, NJ, 21); Pc = np.stack([I(u, range(NJ + 1), J[:, k]) for k in range(3)], 1)
    for _ in range(4): Pc[1:-1] = Pc[1:-1] * .5 + (Pc[2:] + Pc[:-2]) * .25
    def peso(p, J=J, i=i):
        s = min((np.linalg.norm(p - J[k] - (J[k + 1] - J[k]) * c_) + .0, k + c_) for k in range(NJ) for c_ in np.linspace(0, 1, 9))[1]; w = {}
        for k in range(NJ): w["raiz%d_%d" % (i, k + 1)] = max(0., 1 - abs(s - k - .5)) ** 1.0
        if s < .5: w["spine_03"] = .5 - s
        S_ = sum(w.values()); return {b: v / S_ for b, v in w.items()}
    peca("raiz%d" % i, [(*tubo(Pc, [.052, .040, .034, .030, .025, .020], 8), 0)] + [(*tubo(Pc[2:-2:2] + np.array([un(V(math.cos(a), math.sin(a) * .5, math.sin(a))) * .026 * w for a, w in zip(np.linspace(0, 6, 9) + i, np.linspace(1.1, .6, 9))])[:len(Pc[2:-2:2])], [.013, .012, .007], 5), 1)], [cas, cas2], peso, True)
    p = V(*r_); m_ = "raiz%d_m" % i; ld = np.cross(Z_, FM)      # três dedos seguram a máscara por trás
    if i == FORA: DG = [[J[-1] - V(0, 0, .02), p + ld * x * .070 + V(0, 0, z_ * .55), p + ld * x * .115 + V(0, 0, z_), p + ld * x * .085 + FM * .055 + V(0, 0, z_ + .045)] for x, z_ in ((-1., .035), (-.42, .105), (.25, .115), (.95, .060))]      # vazia: garra aberta, com os dedos dobrando para dentro
    peca("garra%d" % i, [(*tubo(d, [.020, .018, .013, .005], 6), 0) for d in DG] if i == FORA else garra(p, FM, .44, TP[i][0], J[-1]), cas, m_, True)
    if i != FORA: peca("mascara%d" % i, mascara(p, FM, .44, *TP[i]), MATS, m_, True)
M.cfg["raizes"] = dict(juntas=[J.tolist() for J in JU], mascara=[list(x) for x in R])
for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = 1.06
M.cfg.update({"volta_em": {"getup": 3}, "raios": {"quadril": (.112, .104), "barriga": (.106, .104), "peito": (.124, .108), "thigh_": (.080, .068), "calf_": (.072, .064), "foot_": (.070, .060), "upperarm_": (.060, .054), "lowerarm_": (.058, .054)}, "vento": {"idle": [0, 1.0, .15]}})
salva(sai)
