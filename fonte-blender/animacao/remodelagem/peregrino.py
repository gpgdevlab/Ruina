"""O PEREGRINO IMÓVEL, chefe de Nocthera. Um viajante que ficou no meio de um passo: o pé da frente ainda não desceu, a ponta do cachecol ainda está no ar, e a geada só pegou do lado de onde vinha o vento.
Chapéu de palha largo com a neve daquela noite, casaco comprido, trouxa nas costas e um cajado com a ampulheta presa na ponta. A areia dela parou a meio caminho.
Corpo do Thor, bem mais fino. uso: python peregrino.py <thor.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; ESC = 1.10; abre(ent, "peregrino"); rg = np.random.default_rng(3)
FICA = ("Corpo", "cabeca", "botal", "botar"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in FICA], exceto=FICA)
OMBRO = .034      # o mesmo corpo emprestado do Zahrak: ombro mais perto do centro e tudo mais fino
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
do_ = np.array(nm)[W.argmax(1)]; alisa("Corpo", lambda P: np.array([1. if x[:5] == "spine" or x[:4] == "clav" or x == "pelvis" else .8 if x[:5] in ("upper", "thigh") else .0 for x in do_]), 26, .5)
alisa("Corpo", lambda P: ((P[:, 1] < -.04) & (P[:, 2] > 1.12) & (P[:, 2] < 1.46) & (np.abs(P[:, 0]) < .16)).astype(float), 60, .5)
for n in ("Corpo", "botal", "botar"): afina(n, {"upperarm": .57, "lowerarm": .66, "spine_03": .74, "spine_02": .78, "spine_01": .80, "pelvis": .70, "thigh": .66, "calf": .72, "clavicle": .74, "foot": .84, "ball": .84})
Z = lambda z: z
car = mat("carmim", (.50, .13, .20)); car2 = mat("carmim_e", (.26, .06, .13)); tra = mat("trama", (.86, .76, .60)); pal = mat("palha", (.76, .66, .44)); pal2 = mat("palha_e", (.42, .34, .24)); cac = mat("cachecol", (.86, .60, .18)); cac2 = mat("cachecol_e", (.52, .32, .12)); gea = mat("geada", (.86, .94, .98)); nev = mat("neve", (.95, .98, 1.))
som = mat("sombra", (.10, .08, .20)); olho = mat("olho", (.70, .95, 1.), 1.4); cal = mat("calca", (.16, .19, .27)); luv = mat("luva", (.27, .25, .32)); cou = mat("couro", (.27, .15, .10)); cou2 = mat("couro_c", (.47, .29, .17)); sol = mat("sola", (.09, .06, .05)); man = mat("manta", (.16, .34, .38)); man2 = mat("manta_c", (.36, .58, .56)); mad = mat("madeira", (.33, .20, .13)); mad2 = mat("madeira_c", (.56, .38, .24)); vid = mat("vidro", (.62, .82, .88)); are = mat("areia", (1., .78, .34), 1.0)
W_ = matriz_pesos(D["Corpo"]); dono = np.array(W_[0])[W_[1].argmax(1)]; apaga("Corpo", np.isin(dono, ["foot_l", "foot_r", "ball_l", "ball_r"]) & (pts(D["Corpo"])[:, 2] < .16)); C.corpo = BC = bvh("Corpo"); C.tr = so_tronco("Corpo"); PT = pele_de("Corpo")
pinta("Corpo", [luv, som, cal, car2], lambda c, d: 1 if d in ("head", "neck_01") else 2 if d[:5] in ("calf_", "foot_", "thigh", "pelvi") else 0 if d[:4] in MAO else 3); D["cabeca"].data.materials.clear(); D["cabeca"].data.materials.append(som)
for n in ("Corpo", "cabeca"): D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons))
def geada(n, corte=.62, rugoso=.30, sem=1, de=(0, -1, .42)):
    """a geada pegou só do lado do vento: pinta as faces viradas para lá, com a borda quebrada"""
    me = D[n].data; me.materials.append(gea); k = len(me.materials) - 1; r = np.random.default_rng(sem); d = un(np.array(de, float)); f = r.uniform(20, 60, (3, 3)); w = r.uniform(0, 6, 3)
    for p in me.polygons: c = np.array(p.center); s = sum(math.sin(f[i] @ c + w[i]) for i in range(3)) / 3; p.material_index = k if np.array(p.normal) @ d > corte + rugoso * s else p.material_index
# ---------------------------------------------------------------- casaco: corpo e mangas largas; a barra vem depois, como pano
casca("casaco", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r"]) & (P[:, 2] > .94), .017, car, apara=14)
for l in "lr":
    casca("manga" + l, "Corpo", lambda P, o, l=l: np.isin(o.astype(str), ["upperarm_" + l, "lowerarm_" + l, "clavicle_" + l]) & (np.abs(P[:, 0]) > .12), lambda P: .015 + .010 * suave(.24, .50, np.abs(P[:, 0])), car, apara=8)
    G_, c_ = membro(BC, "lowerarm_" + l, .50, .90, -180, 180, 1., 25, 6, perfil=[.026, .030, .034, .038, .041, .042]); peca("punho" + l, fora_de(G_, c_, .010, 0, 1, 0), [car, som], "lowerarm_" + l, True); peca("barra_m" + l, tubo(G_[-1], [.0090], 6, .8), tra, "lowerarm_" + l, True); geada("punho" + l, .74, .22, 4)
    geada("manga" + l, .90, .14, 6)
C.tr = so_tronco("Corpo", "casaco")
def ata(nome, pares, e, r, m): peca(nome, tubo([tronco(g_, z, e) for g_, z in pares], [r], 6, .45), m, PT, True)
ata("debrum", ((-64, 1.50), (-72, 1.42), (-82, 1.33), (-90, 1.22), (-95, 1.12), (-98, 1.02)), .008, .013, tra); geada("casaco", .93, .16, 2)
for i, (g_, z) in enumerate(((-78, 1.36), (-87, 1.25), (-93, 1.14))): b_ = base_local(g_ + 9, z, .012); peca("botao%d" % i, [(*bola(b_[0], (.013, .013, .013), 8, 6), 0)], cou2, PT)
# ---------------------------------------------------------------- barra do casaco até o joelho, aberta na frente. A faixa de trama clara corre na beira
def COX(p): k = float(suave(1.0, .62, p[2])) * .70; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
for nome, g0, g1, r0, sem in (("aba_l", -80, 100, 0., 3), ("aba_r", -74, -276, .012, 5)):
    NL, NC = 9, 9; G = [[elipse(g_, 1.030 - .600 * q, .130 + r0 + .120 * q, .116 + r0 + .120 * q, -.028) for g_ in np.linspace(g0, g1, NC)] for q in np.linspace(0, 1, NL)]
    pano(nome, G, "pelvis", COX, [1, .60, .24, .10, .04, .020, .012, .008, .006], folga=.015 + r0, vento=.35, bate=("tronco", "pernas"), peso=2.2, dobra=.20, dentro=.25, inercia=.14, macio=True); us = np.linspace(0, NC - 1, 65); q_ = np.random.default_rng(sem); g27 = q_.uniform(.5, 1.9, 27); ge = np.interp(us, np.linspace(0, NC - 1, 27), g27)
    veste(nome, nome, np.tile(us, (40, 1)), np.tile(np.linspace(0, NL - 1, 40)[:, None], (1, 65)), .011, [car, car2, tra, gea], 0, 1, 1, desloca=.003, pinta_=lambda u, q, us=us, ge=ge, g27=g27: 3 if u < I(q, np.linspace(0, NL - 1, 27), g27 * .62) or q > NL - 1 - .16 * I(u, us, ge) else (2 if int(u * 5.0) % 2 or abs(q - (NL - 1.72)) > .15 else 1) if NL - 2.05 < q < NL - 1.40 else 0)
CIN = {"pelvis": .5, "spine_01": .5}; AN = np.linspace(-180, 180, 41); peca("cinto", fora_de(np.array([[tronco(g_, z, .012) for g_ in AN] for z in np.linspace(1.065, 1.010, 3)]), V(0, -.03, 1.03), .012), cou, CIN, True); b_ = base_local(-97, 1.037, .030); peca("fivela", [(*caixa(b_[0], (b_[1], b_[2], b_[3]), (.026, .022, .008)), 0)], mad2, CIN)
# ---------------------------------------------------------------- cachecol: duas voltas até o nariz e a ponta parada no ar, dura de gelo. Ela é rígida de propósito: é o vento de outra hora
def aro(k, z, y, n=33, cai=.030): return [V(k * .105 * math.cos(f), y + k * .100 * math.sin(f), z + cai * math.sin(f)) for f in np.linspace(0, 2 * math.pi, n)]
CO = {"spine_03": .50, "neck_01": .50}; peca("cachecol", [(*tubo(aro(1.10, 1.545, -.030), [.034], 8, .85), 0), (*tubo(aro(.98, 1.588, -.040), [.036], 8, .95), 1)], [cac, cac2], CO, True); PH = {"neck_01": .25, "head": .75}; peca("cachecol_c", [(*tubo(aro(.92, 1.640, -.052, cai=.012), [.037], 8, 1.), 1), (*tubo(aro(.98, 1.683, -.066, cai=.016), [.034], 8, 1.1), 0)], [cac, cac2], PH, True); geada("cachecol", .90, .16, 3, (0, -1, .1)); geada("cachecol_c", .84, .2, 8, (0, -1, .1))
N_ = 30; q = np.linspace(0, 1, N_); cx_ = np.array([V(-.075 - .030 * math.sin(5.2 * a), .060 + .56 * a, 1.590 + .150 * a + .034 * math.sin(7.6 * a + .3)) for a in q]); w_ = .046 + .020 * np.sin(math.pi * np.minimum(1, q * 1.6) / 2)
G = np.array([[c + V(-.018 * math.sin(4.4 * a + 1.1 + .8 * s), 0, s * w) + V(0, -.05 * (a > .985) * (int((s + 1) * 3.99) % 2), 0) for s in np.linspace(-1, 1, 9)] for c, w, a in zip(cx_, w_, q)]); peca("ponta", fora_de(G, V(.6, .3, 1.6), .012, 0, 0, 0), cac, "cauda", True); osso_arma(V(-.075, .060, 1.590), "spine_03", "cauda")
me = D["ponta"].data; [me.materials.append(x) for x in (cac2, gea)]
for p in me.polygons: y = (p.center[1] - .060) / .56; s = math.sin(p.center[2] * 90 + p.center[1] * 31) * .05; p.material_index = 2 if y > .84 + s else 1 if .60 < y < .66 or .70 < y < .76 else 0
# ---------------------------------------------------------------- chapéu largo de palha, com um palmo de neve em cima; embaixo dele só sombra e dois olhos claros
IN = math.radians(7); eh = un(V(0, -math.sin(IN), math.cos(IN))); CH = V(0, -.062, 1.835); HD = "head"; CP = "chapeu"; osso_arma(CH, "head", CP)      # osso próprio: caído, ele tomba no rosto (peregrino_tomba.py)
P_, F_ = torno(CH, eh, [(-.030, .262), (-.018, .270), (-.006, .262), (.024, .205), (.062, .140), (.108, .078), (.142, .030), (.150, .004)], 32); peca("chapeu", (P_, F_), pal, CP, True); P_, F_ = torno(CH, eh, [(-.028, .260), (.000, .190), (.022, .120), (.034, .004)], 32); peca("chapeu_d", (P_, F_), pal2, CP, True)
peca("chapeu_t", [(*torno(CH, eh, [(s - .003, r), (s, r + .006), (s + .003, r)], 32), 0) for s, r in ((.024, .206), (.062, .141))] + [(*tubo([CH + (V(math.cos(f), math.sin(f), 0) - eh * (V(math.cos(f), math.sin(f), 0) @ eh)) * .266 - eh * .018 for f in np.linspace(0, 2 * math.pi, 41)], [.0085], 6), 0)], pal2, CP, True)
rg = np.random.default_rng(9); fr_ = np.linspace(0, 2 * math.pi, 41); br = np.interp(fr_, np.linspace(0, 2 * math.pi, 15), np.r_[rg.uniform(-.030, .034, 14), 0]); br[-1] = br[0]; alt = lambda r: I(r, [.004, .030, .078, .140, .205, .262], [.150, .142, .108, .062, .024, -.006]); a1 = un(np.cross(eh, X_)); a0 = np.cross(a1, eh)
G = np.array([[(lambda r: CH + (a0 * math.cos(f) + a1 * math.sin(f)) * r + eh * (alt(r) + .024 * math.sin(math.pi * min(1, .12 + .88 * (1 - k))) ** .5))((.176 + b - .030 * math.sin(f)) * k + .003) for f, b in zip(fr_, br)] for k in np.linspace(1, 0, 8)]); peca("neve", fora_de(G, CH, .014, 0, 0, 0), nev, CP, True)
alisa("cabeca", lambda P: suave(-.09, -.12, P[:, 1]), 60, .5); C_ = pts("cabeca"); apaga("cabeca", C_[:, 2] < 1.665)      # sem nariz nem boca: sombra lisa
OL = V(0, -.070, 1.750); BH = bvh("cabeca"); H = []
for s in (1, -1):
    pp = []
    for az in np.linspace(13, 37, 5): a = math.radians(az * s); d = V(math.sin(a), -math.cos(a), 0); q = BH.ray_cast(Vector(OL + d * .3), Vector(-d)); pp.append((np.array(q[0]) if q[0] is not None else OL + d * .08) + d * .008)
    H.append((*tubo(pp, [.009, .0135, .0145, .0135, .009], 6, .8), 0))
peca("olhos", H, olho, HD)
# ---------------------------------------------------------------- trouxa: saco de couro com a manta enrolada em cima. De lado se vê a espiral da manta
CS = {"spine_03": .6, "spine_02": .4}; yb = float(tronco(90, 1.25, 0)[1]) + .020; peca("saco", [(*caixa(V(0, yb + .072, 1.225), (X_, Y_, Z_), (.150, .082, .185), .30), 0), (*caixa(V(0, yb + .080, 1.352), (X_, Y_, Z_), (.158, .094, .060), .35), 1), (*caixa(V(-.150, yb + .070, 1.165), (Y_, Z_, X_), (.058, .070, .030), .30), 1)], [cou, cou2], CS, True)
MR = V(0, yb + .070, 1.482); q = [(MR + V(x, 0, 0), r) for x, r in ((-.235, .066), (-.228, .076), (.228, .076), (.235, .066))]; P_, F_ = torno(MR, X_, [(x[0], r) for (x, r) in q], 20); n = 20; peca("manta", [(P_, [f for f in F_ if len(f) == 4], 0), (P_, [f for f in F_ if len(f) != 4], 1)], [man, man2], CS, True)
peca("manta_e", [(*tubo([MR + V(s * .238, math.cos(f) * f * .0066, math.sin(f) * f * .0066) for f in np.linspace(1.2, 10.4, 34)], [.0088], 5), 0) for s in (-1, 1)], man, CS); peca("manta_f", [(*torno(MR + V(x, 0, 0), X_, [(-.013, .076), (-.011, .083), (.011, .083), (.013, .076)], 20), k) for x, k in ((-.150, 0), (.150, 0), (-.095, 1), (.095, 1))], [cou, man2], CS, True); geada("manta", .60, .3, 12, (0, .2, 1)); geada("saco", .72, .25, 13, (0, .1, 1))
for s in (-1, 1): ata("alca%d" % s, [(-90 + s * a, z) for a, z in ((64, 1.10), (52, 1.20), (42, 1.32), (40, 1.42), (52, 1.50))], .012, .015, cou)
# ---------------------------------------------------------------- botas de estrada, com geada na ponta
for l in "lr":
    n = "bota" + l; D[n].data.materials.clear(); D[n].data.materials.append(cou); D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons)); b0 = h("ball_" + l) * [1, 1, 0]; f_ = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_)
    PB = pts(D[n]); PB = PB[PB[:, 2] < .05]; yb = (PB - b0) @ f_; y0b, y1b = yb.min(), yb.max(); q = lambda x, y, z: b0 + e_ * x + f_ * y + V(0, 0, z)
    for nome, ossinho, y0, y1, w0, w1 in (("sola_f", "ball_" + l, -.030, y1b + .004, .044, .036), ("sola_t", "foot_" + l, y0b - .004, -.022, .036, .044)):
        ys = np.linspace(y0, y1, 7); L_ = I(ys, [y0, (y0 + y1) / 2, y1], [w0 * .86, max(w0, w1), w1 * .72]); PP = [q(s * w, y, z) for z in (.006, -.034) for s, seq in ((1, zip(ys, L_)), (-1, list(zip(ys, L_))[::-1])) for y, w in seq]; m = 14
        peca(nome + l, (np.array(PP), [(i, (i + 1) % m, m + (i + 1) % m, m + i)[::-1] for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))[::-1]]), sol, ossinho)
    alisa(n, lambda P, l=l: suave(.10, .05, P[:, 2]) * suave(-.03, .02, (P - b0) @ f_), 40, .5); PB = pts(D[n]); PB = PB[(PB[:, 2] < .09) & ((PB - b0) @ f_ > -.02)]; lg = np.abs((PB - b0) @ e_).max(); cx_ = ((PB - b0) @ e_).max() + ((PB - b0) @ e_).min()
    peca("biqueira" + l, [(*bola(b0 + e_ * cx_ / 2 + f_ * (y1b * .14) + V(0, 0, .024), (lg * 1.04, y1b * .97, .046), 14, 9, (e_, f_, Z_)), 0)], cou, "ball_" + l, True)
    BT = bvh("Corpo", n); G_, c_ = membro(BT, "calf_" + l, .34, .92, -180, 180, .010, 25, 8); peca("cano" + l, fora_de(G_, c_, .008), cou2, "calf_" + l, True); BT = bvh("Corpo", n, "cano" + l)
    geada("bota" + l, .74, .26, 21); geada("biqueira" + l, .66, .28, 22); geada("cano" + l, .80, .22, 23)
    anel_perna("tira%s" % l, "calf_" + l, .40, .47, .010, cou, BT); anel_perna("tirb%s" % l, "calf_" + l, .70, .77, .010, cou, BT)
# ---------------------------------------------------------------- cajado: haste torta de tanto andar e, na ponta, a ampulheta presa entre dois discos
pega("l", ESC, (42, 125, 190)); pc, la, fr, pa = pega("r", ESC, (42, 125, 190)); o0 = h("hand_r"); osso_arma(o0 + (pc - o0) / ESC, "hand_r", "lanca"); c0 = pc + solta("lanca", "r"); d = la; e1 = un(np.cross(d, pa)); e2 = np.cross(d, e1); q = lambda x, a=0., b=0.: c0 + d * x + e1 * a + e2 * b
CABO, PONTA = -1.05, .80; xs = np.linspace(CABO, .47, 24); pt = [(*tubo([q(x, .007 * math.sin(x * 9), .006 * math.cos(x * 7)) for x in xs], [.0165, .0185, .0195, .0180, .0190], 9), 0)] + [(*torno(q(x, .007 * math.sin(x * 9), .006 * math.cos(x * 7)), d, [(-.014, .017), (-.008, .0245), (.008, .0245), (.014, .017)], 9), 0) for x in (-.72, -.41, .27)]
for x in np.arange(-.085, .10, .021): pt.append((*torno(q(x), d, [(-.010, .018), (-.006, .0225), (.006, .0225), (.010, .018)], 9), 5))
pt.append((*torno(q(CABO), d, [(-.018, .006), (-.010, .020), (.045, .0225), (.052, .018)], 9), 4)); X0, X1, RD = .490, .780, .078; X = (X0 + X1) / 2
for x in (X0, X1): pt += [(*torno(q(x), d, [(-.016, .050), (-.012, RD), (.012, RD), (.016, .050)], 14), 1), (*torno(q(x), d, [(-.006, RD + .001), (0, RD + .006), (.006, RD + .001)], 14), 0)]
for k in range(3): a = 2 * math.pi * (k + .25) / 3; pt.append((*tubo([q(x, .066 * math.cos(a), .066 * math.sin(a)) for x in (X0, X1)], [.0085], 6), 1))
hv = X1 - X - .014; pt.append((*torno(q(X), d, [(-hv, .044), (-hv * .80, .053), (-hv * .50, .046), (-hv * .18, .017), (0, .008), (hv * .18, .017), (hv * .50, .046), (hv * .80, .053), (hv, .044)], 12), 2))
pt += [(*torno(q(X), d, [(hv * .10, .004), (hv * .20, .021), (hv * .50, .050), (hv * .62, .054), (hv * .64, .010)], 12), 3), (*torno(q(X), d, [(-hv * .99, .047), (-hv * .80, .055), (-hv * .66, .030), (-hv * .55, .004)], 12), 3), (*tubo([q(X + hv * .1), q(X - hv * .34)], [.0062], 5), 3)]      # a de cima ainda quase cheia, um fio, e um montinho embaixo
pt.append((*torno(q(X1), d, [(.012, .068), (.026, .058), (.034, .030), (.036, .004)], 12), 6))      # neve no disco de cima
peca("lanca", pt, [mad, mad2, vid, are, cou, cac, nev], "lanca"); osso_arma(q(X), "lanca", "arma"); osso_arma(q(CABO + .06), "lanca", "arma_b")
M.cfg["lanca"] = dict(o=o0.tolist(), pc=pc.tolist(), la=la.tolist(), fr=fr.tolist(), pa=pa.tolist(), cabo=CABO, ponta=PONTA); aparece("lanca", menos={"passinho": [0, 999]})
o1 = h("hand_l"); pl, ll, fl, pp = pega("l", ESC, (42, 125, 190)); M.cfg["lanca_l"] = dict(o=o1.tolist(), pc=pl.tolist(), la=ll.tolist(), fr=fl.tolist(), pa=pp.tolist())
M.cfg.update({"volta_em": {"getup": 3}, "solta_do_braco": ["aba_l", "aba_r"], "raios": {"quadril": (.128, .118), "barriga": (.130, .128), "peito": (.155, .124), "thigh_": (.098, .082), "calf_": (.086, .076), "foot_": (.072, .060), "upperarm_": (.082, .076), "lowerarm_": (.086, .080)}, "vento": {"idle": [0, .0, .0], "victory": [0, .3, .05], "intro": [0, .3, .05]}}); salva(sai)
