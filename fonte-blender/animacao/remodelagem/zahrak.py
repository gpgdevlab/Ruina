"""ZAHRAK, o guardião do poço. Alto e magro: máscara de bronze lisa com o sol cortado por uma linha (a linha é a fenda dos olhos), turbante, um ombro só de
armadura gasta, faixa larga na cintura e saia comprida cor de areia. Na mão de cá, a corrente com o balde do poço; na de lá, uma lâmina curva curta.
A corrente e o balde têm ossos próprios, presos na bacia: quem diz onde eles estão em cada quadro é o corrente.py. A lâmina usa o osso "lanca", porque sai do lanca_poses.py.
Corpo do Thor, bem mais fino. uso: python zahrak.py <thor.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; ESC = 1.09; abre(ent, "zahrak"); rg = np.random.default_rng(7)
FICA = ("Corpo", "cabeca", "botal", "botar"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in FICA], exceto=FICA)
OMBRO = .034      # corpo emprestado de um lutador pesado: ombro mais perto do centro, músculo alisado e tudo mais fino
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
alisa("Corpo", lambda P: ((P[:, 1] < -.04) & (P[:, 2] > 1.12) & (P[:, 2] < 1.46) & (np.abs(P[:, 0]) < .16)).astype(float), 60, .5)      # peito chato: o do Thor saltava por baixo do pano fino
for n in ("Corpo", "botal", "botar"): afina(n, {"upperarm": .57, "lowerarm": .66, "spine_03": .76, "spine_02": .80, "spine_01": .82, "pelvis": .70, "thigh": .68, "calf": .76, "clavicle": .74, "foot": .84, "ball": .84})
are = mat("areia", (.74, .58, .36)); are2 = mat("areia_e", (.46, .32, .18)); oc = mat("ocre", (.52, .29, .12)); oc2 = mat("ocre_e", (.30, .16, .08)); fai = mat("faixa", (.05, .22, .27)); fai2 = mat("faixa_e", (.03, .12, .16))
bro = mat("bronze", (.62, .38, .16)); bro2 = mat("bronze_e", (.30, .17, .08)); bro3 = mat("bronze_c", (.90, .66, .34)); zin = mat("zinabre", (.22, .46, .38)); vaz = mat("escuro", (.03, .02, .03)); pele = mat("pele", (.34, .19, .12)); cal = mat("calca", (.25, .18, .14)); cou = mat("couro", (.20, .11, .07)); cou2 = mat("couro_c", (.40, .25, .14)); sol = mat("sola", (.09, .06, .05))
fer = mat("ferro", (.30, .28, .30)); aco = mat("lamina", (.60, .60, .62)); fio_ = mat("fio", (.92, .92, .92)); gaze = mat("gaze", (.80, .70, .55))
W_ = matriz_pesos(D["Corpo"]); apaga("Corpo", np.isin(np.array(W_[0])[W_[1].argmax(1)], ["foot_l", "foot_r", "ball_l", "ball_r"]) & (pts(D["Corpo"])[:, 2] < .16))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 1
    if d[:5] in ("calf_", "foot_", "thigh", "pelvi"): return 2
    return 0 if d[-2:] == "_r" or d[:4] in MAO else 3
pinta("Corpo", [pele, oc2, cal, are2], cor_corpo); D["cabeca"].data.materials.clear(); D["cabeca"].data.materials.append(oc2)
for n in ("Corpo", "cabeca"): D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons))
C.corpo = BC = bvh("Corpo"); C.tr = so_tronco("Corpo"); PT = pele_de("Corpo"); BH = bvh("cabeca"); CR_ = V(0, -.070, 1.765)
def couro_cab(az, el, e=0.):
    a, q = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)); x = BH.ray_cast(Vector(CR_ + d * .4), Vector(-d)); return (np.array(x[0]) if x[0] is not None else CR_ + d * .08) + d * e, d
# ---------------------------------------------------------------- máscara: um oval liso de bronze. O sol sai dela em relevo e uma fenda corta o disco ao meio
ZT, ZB = 1.845, 1.602; us_, vs_ = np.linspace(-1, 1, 41), np.linspace(0, 1, 34); LARG = lambda v: I(v, [0, .30, .55, .80, 1], [66, 80, 76, 56, 24])
def cabeca_em(az, z): a = math.radians(az); d = V(math.sin(a), -math.cos(a), 0); q = BH.ray_cast(Vector(V(0, -.070, z) + d * .4), Vector(-d)); return (np.array(q[0]) if q[0] is not None else V(0, -.070, z) + d * .07), d
RB = np.array([[(lambda pd: (pd[0] - V(0, -.070, 0)) @ pd[1])(cabeca_em(u * LARG(v), max(ZT + (ZB - ZT) * v, 1.650))) for u in us_] for v in vs_])
for _ in range(120): x_ = np.pad(RB, 1, mode="edge"); RB = (x_[:-2, 1:-1] + x_[2:, 1:-1] + x_[1:-1, :-2] + x_[1:-1, 2:]) / 4
def masc(u, v, e=0.):
    """u: -1..1 de têmpora a têmpora; v: 0 na testa, 1 no queixo"""
    a = math.radians(u * LARG(v)); d = V(math.sin(a), -math.cos(a), 0); q = (u + 1) * 20; w = v * 33; i, k = min(int(w), 32), min(int(q), 39); r = (RB[i, k] * (1 - q + k) + RB[i, k + 1] * (q - k)) * (1 - w + i) + (RB[i + 1, k] * (1 - q + k) + RB[i + 1, k + 1] * (q - k)) * (w - i)
    quilha = .012 * max(0, 1 - abs(u) * 2.2) * I(v, [0, .35, .8, 1], [.3, .8, 1.3, 1.]); return V(0, -.070, ZT + (ZB - ZT) * v) + d * (r + .020 + e + quilha - .012 * float(suave(.86, 1, v)))
G = np.array([[masc(u, v) for u in us_] for v in vs_]); peca("mascara", fora_de(G, CR_, .012, 0, 1, 1), [bro, bro2], "head", True); P = pts(D["cabeca"]); apaga("cabeca", (P[:, 1] < -.115) & (P[:, 2] < 1.835) & (np.abs(P[:, 0]) < .075))
VS = .50; SU, SV = .50, .262; disco = lambda f, r, e: masc(SU * r * math.cos(f), VS - SV * r * math.sin(f), e + .004)
peca("sol_c", tubo([disco(math.radians(f), 1., .006) for f in np.linspace(14, 166, 25)], [.0095], 6, .7), bro3, "head", True)
peca("sol_m", fora_de(np.array([[disco(math.radians(f), r, .004) for f in np.linspace(16, 164, 17)] for r in (.05, .35, .65, .88)]), CR_, .004), bro3, "head", True)      # a metade de cima brilha; a de baixo são três riscos: o reflexo dele na água
peca("reflexo", [tubo([masc(u, v, .007) for u in np.linspace(-w, w, 9)], [.0030, .0075, .0030], 6, .6) for w, v in ((.36, .575), (.24, .640), (.12, .705))], bro2, "head", True)
peca("raios", [tubo([disco(math.radians(f), r, .005) for r in (1.20, 1.42)], [.0062, .0040], 5, .7) for f in (26, 58, 90, 122, 154)], bro3, "head")
G = np.array([[masc(u, VS + s_ * I(abs(u), [0, .7, .95], [.030, .028, .010]), .009) for u in np.linspace(-.95, .95, 31)] for s_ in (-1, 0, 1)]); peca("fenda", fora_de(G, CR_, .004), vaz, "head", True)
peca("borda_m", tubo([masc(u, v, .003) for u, v in [(-1, v) for v in np.linspace(.04, .97, 16)] + [(u, .985) for u in np.linspace(-.9, .9, 9)] + [(1, v) for v in np.linspace(.97, .04, 16)]], [.0075], 6, .8), bro2, "head", True)
# ---------------------------------------------------------------- turbante: voltas largas de pano, uma por cima da outra, tortas; a sobra cai nas costas
def volta(el, incl, giro, r, e, n=40): return tubo([couro_cab(a, el + incl * math.cos(math.radians(a - giro)), e)[0] for a in np.linspace(-180, 180, n)], [r], 8, .62, V(0, 0, 1))
peca("turbante", [(*volta(el, inc, gi, r, e), m) for el, inc, gi, r, e, m in ((-20, 4, 0, .030, .004, 1), (4, 32, 0, .034, .016, 0), (18, 22, 25, .034, .024, 1), (27, 16, -30, .035, .028, 0), (40, 13, 20, .035, .026, 0), (54, 11, -20, .036, .020, 1), (68, 8, 40, .036, .016, 0))] + [(*bola(couro_cab(180, 84, .012)[0], (.060, .066, .030), 14, 8), 0)], [are, are2], "head", True)
p_, d_ = couro_cab(-150, 2, .042); peca("no_t", [(*bola(p_, (.030, .024, .034), 10, 7), 0)], are, "head", True)
NL, NC = 9, 4; G = [[p_ + V((x - .4) * .052 * (1 + .35 * q), .012 + .10 * min(1, q * 2.2) + .05 * q, -.56 * q) for x in np.linspace(0, 1, NC)] for q in np.linspace(0, 1, NL)]; pano("sobra", G, "head", lambda p: {"head": 1.}, [1, .35, .06, .015, .006, 0, 0, 0, 0], folga=.018, vento=1.0, bate=("tronco", "bracos"), peso=1.2, dobra=.12, dentro=.3, inercia=.3)
us = np.linspace(0, NC - 1, 25); fim = 1 - .10 * np.abs(np.sin(us * 3.1)) - .06 * us / 3; veste("sobra", "sobra", np.tile(us, (36, 1)), np.linspace(0, 1, 36)[:, None] * fim * (NL - 1), .010, [are, are2, oc], 0, 1, 1, pinta_=lambda u, q: 2 if (NL - 1) * .74 < q < (NL - 1) * .80 else 0)
# ---------------------------------------------------------------- túnica cruzada sem manga do lado de cá, pano no pescoço, manga larga do lado de lá
casca("tunica", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r"]) & (P[:, 2] > .960), .010, are, apara=12)
casca("manga", "Corpo", lambda P, o: np.isin(o.astype(str), ["upperarm_l", "lowerarm_l", "clavicle_l"]) & (P[:, 0] > .10), lambda P: .014 + .016 * suave(.22, .42, P[:, 0]), are, apara=8); C.tr = so_tronco("Corpo", "tunica")
def ata(nome, pares, e, r, m): peca(nome, tubo([tronco(g_, z, e) for g_, z in pares], [r], 6, .45), m, PT, True)
ata("debrum", ((-52, 1.50), (-62, 1.44), (-76, 1.37), (-92, 1.30), (-108, 1.23), (-122, 1.16), (-134, 1.10)), .010, .018, are2); ata("debrum_b", ((-128, 1.50), (-118, 1.44), (-104, 1.375), (-94, 1.33)), .009, .016, are2)
def aro(k, z, y, n=33): return [V(k * .105 * math.cos(f), y + k * .098 * math.sin(f), z - .030 * math.sin(f) * -1) for f in np.linspace(0, 2 * math.pi, n)]
peca("cachecol", [(*tubo(aro(1.12, 1.545, -.030), [.032], 8, .8), 0), (*tubo(aro(.96, 1.585, -.034), [.034], 8, .9), 1), (*tubo(aro(.74, 1.625, -.030), [.034], 8, 1.), 1)], [oc, oc2], {"spine_03": .55, "neck_01": .45}, True)
# ---------------------------------------------------------------- faixa larga da cintura, em três voltas
CIN = {"pelvis": .5, "spine_01": .5}; AN = np.linspace(-180, 180, 41); cinta_ = lambda z0, z1, e, k=0., g0=0.: np.array([[tronco(g_, z + k * math.cos(math.radians(g_ - g0)), e) for g_ in AN] for z in np.linspace(z1, z0, 4)])
for i, (z0, z1, e, k, g0, m) in enumerate(((.975, 1.050, .018, .010, 0, fai), (1.040, 1.120, .020, -.012, 40, fai), (1.012, 1.072, .030, .020, 80, fai2))): peca("faixa%d" % i, fora_de(cinta_(z0, z1, e, k, g0), V(0, -.03, 1.04), .012), m, CIN, True)
# ---------------------------------------------------------------- saia comprida: duas abas que se cruzam atrás e abrem na frente, para a perna passar
def COX(p): k = float(suave(1.0, .62, p[2])) * .70; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
for nome, g0, g1, r0, sem in (("saia_l", -80, 112, 0., 3), ("saia_r", -72, -288, .012, 5)):
    NL, NC = 10, 9; G = [[elipse(g_, 1.020 - .845 * q, .126 + r0 + .118 * q, .112 + r0 + .125 * q, -.028) for g_ in np.linspace(g0, g1, NC)] for q in np.linspace(0, 1, NL)]
    pano(nome, G, "pelvis", COX, [1, .55, .16, .05, .015, .005, 0, 0, 0, 0], folga=.014 + r0, vento=.55, bate=("tronco", "pernas"), peso=2.2, dobra=.12, dentro=.25, inercia=.18, macio=True); us = np.linspace(0, NC - 1, 65); rg = np.random.default_rng(sem); fim = 1 - .05 * np.abs(np.sin(us * 2.7 + sem)) - np.interp(us, np.linspace(0, NC - 1, 23), rg.uniform(0, .045, 23)); f3 = lambda u, us=us, fim=fim: float(I(u, us, fim)) * (NL - 1)
    veste(nome, nome, np.tile(us, (46, 1)), np.linspace(0, 1, 46)[:, None] * fim * (NL - 1), .010, [are, are2, oc], 0, 1, 1, desloca=.003, pinta_=lambda u, q, f3=f3: 2 if f3(u) - 1.05 < q < f3(u) - .62 else 1 if u < .32 or q > f3(u) - .16 else 0)
# ---------------------------------------------------------------- botas de couro macio com gaze enrolada
for l in "lr":
    n = "bota" + l; D[n].data.materials.clear(); D[n].data.materials.append(cou); D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons)); b0 = h("ball_" + l) * [1, 1, 0]; f_ = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_)
    PB = pts(D[n]); PB = PB[PB[:, 2] < .05]; yb = (PB - b0) @ f_; y0b, y1b = yb.min(), yb.max(); q = lambda x, y, z: b0 + e_ * x + f_ * y + V(0, 0, z)
    for nome, ossinho, y0, y1, w0, w1 in (("sola_f", "ball_" + l, -.030, y1b + .004, .044, .036), ("sola_t", "foot_" + l, y0b - .004, -.022, .036, .044)):
        ys = np.linspace(y0, y1, 7); L_ = I(ys, [y0, (y0 + y1) / 2, y1], [w0 * .86, max(w0, w1), w1 * .72]); PP = [q(s * w, y, z) for z in (.006, -.034) for s, seq in ((1, zip(ys, L_)), (-1, list(zip(ys, L_))[::-1])) for y, w in seq]; m = 14
        peca(nome + l, (np.array(PP), [(i, (i + 1) % m, m + (i + 1) % m, m + i)[::-1] for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))[::-1]]), sol, ossinho)
    alisa(n, lambda P, l=l: suave(.10, .05, P[:, 2]) * suave(-.03, .02, (P - b0) @ f_), 40, .5); PB = pts(D[n]); PB = PB[(PB[:, 2] < .09) & ((PB - b0) @ f_ > -.02)]; lg = np.abs((PB - b0) @ e_).max(); cx_ = ((PB - b0) @ e_).max() + ((PB - b0) @ e_).min()
    peca("biqueira" + l, [(*bola(b0 + e_ * cx_ / 2 + f_ * (y1b * .14) + V(0, 0, .024), (lg * 1.04, y1b * .97, .046), 14, 9, (e_, f_, Z_)), 0)], cou, "ball_" + l, True)
    BT = bvh("Corpo", n); G_, c_ = membro(BT, "calf_" + l, .34, .92, -180, 180, .010, 25, 8); peca("cano" + l, fora_de(G_, c_, .008), cou2, "calf_" + l, True); BT = bvh("Corpo", n, "cano" + l)
    for i, x in enumerate((.36, .52, .68, .84)): anel_perna("gaze_p%d%s" % (i, l), "calf_" + l, x, x + .085, .006, gaze if i % 2 else cou, BT)
    G_, c_ = membro(BC, "lowerarm_" + l, .62, .97, -180, 180, .007 if l == "r" else .020, 21, 5); peca("punho" + l, fora_de(G_, c_, .007), gaze, "lowerarm_" + l, True)
# ---------------------------------------------------------------- ombro de armadura gasta: cúpula e três lâminas que descem no braço, com a correia que o prende no peito
c0 = h("upperarm_r"); ax = un(t("upperarm_r") - c0); fo = V(-1, 0, 0)
def cupula(r, a0, a1, e0, e1, nx=21, ny=8): return np.array([[c0 + V(.022, 0, -.012) + V(-math.cos(math.radians(a)) * math.cos(math.radians(b)), math.sin(math.radians(a)) * math.cos(math.radians(b)) * 1.02, math.sin(math.radians(b)) * .98) * r for a in np.linspace(a0, a1, nx)] for b in np.linspace(e1, e0, ny)])
OMB_ = {"clavicle_r": .55, "upperarm_r": .45}; peca("ombro", fora_de(cupula(.108, -95, 95, 4, 84), c0, .011, 0, 1, 1), [bro, bro2], OMB_, True)
peca("ombro_b", [tubo(cupula(.112, -95, 95, 4, 84)[-1], [.0085], 6, .8), tubo(cupula(.112, -95, 95, 40, 84)[-1], [.0060], 6, .8)], bro3, OMB_, True)
for i, (s0, s1, e, k) in enumerate(((.10, .34, .040, .75), (.27, .48, .031, .95))): placa_membro("lam%d" % i, "upperarm_r", s0, s1, -78, 78, e, [bro, bro2], BC, frente=(-1, 0, 0), esp=.009, perfil=[1.1, 1, .95, .95, 1, 1.15], solto={"upperarm_r": k, "clavicle_r": 1 - k}); G_, c_ = membro(BC, "upperarm_r", s1 - .015, s1, -78, 78, e * 1.15 + .010, 11, 2, (-1, 0, 0)); peca("lam_b%d" % i, tubo(G_[1], [.0065], 6, .8), zin if i else bro3, {"upperarm_r": k, "clavicle_r": 1 - k}, True)
rg = np.random.default_rng(4); Gc = cupula(.1145, -95, 95, 4, 84, 41, 21); H = []
for a, b, w in ((13, 14, .020), (27, 8, .015), (22, 17, .017), (33, 15, .013)): H.append((*bola(Gc[b, a], (w, w * .8, w * .8), 8, 6), 0))      # manchas de zinabre: o bronze que passou anos na água
peca("mancha", H, zin, OMB_, True)
ata("correia", ((-138, 1.47), (-124, 1.42), (-108, 1.36), (-90, 1.30), (-70, 1.25), (-48, 1.21), (-22, 1.18), (10, 1.18)), .014, .014, cou)
# ---------------------------------------------------------------- corrente: a sobra vai enrolada no antebraço; o resto são elos soltos, um osso cada
ESP, NE = .046, 34
def elo(c, d, n, k=1.):
    """um elo: anel comprido na direção d, deitado no plano (d, n)"""
    d, n = un(d), un(n); b = np.cross(d, n); p = [np.asarray(c) + d * math.cos(f) * .031 * k + n * math.sin(f) * .0165 * k for f in np.linspace(0, 2 * math.pi, 11)]; return tubo(p, [.0088 * k], 5, 1., b)
a_, b_ = h("lowerarm_r"), t("lowerarm_r"); ex = un(b_ - a_); H = []; vt = 2.6; m = 25
for i in range(m):
    u = (i + .5) / m; s = .18 + .42 * u; f = 360 * vt * u; q = lambda f, s: membro(BC, "lowerarm_r", s, s + .01, f, f + 1, .014, 2, 2)[0][0][0]; p, p2 = q((f + 180) % 360 - 180, s), q((f + 12 + 180) % 360 - 180, s + .004); o_ = un(p - (a_ + ex * ((p - a_) @ ex))); H.append(elo(p, p2 - p, o_ if i % 2 else np.cross(un(p2 - p), o_), .92))
peca("volta_c", H, fer, "lowerarm_r")
B0 = V(-.34, -.02, .62); osso_arma(B0, "pelvis", "balde")
for i in range(NE): osso_arma(B0 + V(0, 0, ESP * (i + .5)), "pelvis", "elo_%02d" % i)
peca("elos", [elo(B0 + V(0, 0, ESP * (i + .5)), Z_, X_ if i % 2 else Y_) for i in range(NE)], fer, ["elo_%02d" % i for i in range(NE)])
# o balde: alça em arco, corpo de bronze mais largo na boca, dois aros, fundo pesado e o sol cortado de cada lado. A boca fica virada para a corrente
AL, BC_, FU = .115, -.115, -.335; per = [(BC_ + .004, .108), (BC_, .118), (BC_ - .018, .118), (BC_ - .022, .110), (-.215, .101), (-.219, .108), (-.236, .107), (-.240, .099), (FU + .034, .090), (FU + .030, .099), (FU, .097), (FU - .006, .080)]; Q = []
P_, F_ = torno(B0, Z_, [(z, r) for z, r in per], 20); n = 20
for f in F_:
    if len(f) == n: Q.append((P_, [f], 3 if min(f) == 0 else 1)); continue
    j = min(f) // n; Q.append((P_, [f], 2 if j in (1, 5, 9, 10) else 0))
F0, F1, F2, F3 = ([q[1][0] for q in Q if q[2] == k] for k in range(4)); PB_ = [(P_, F0, 0), (P_, F1, 1), (P_, F2, 2), (P_, F3, 3)]
PB_.append((*tubo([B0 + V(.112 * math.cos(f), 0, BC_ - .008 + math.sin(f) * .108) for f in np.linspace(0, math.pi, 17)], [.0095], 7), 1)); PB_ += [(*bola(B0 + V(s * .114, 0, BC_ - .010), (.018, .018, .018), 8, 6), 2) for s in (1, -1)]
for g_ in (0, 90, 180, 270):
    r_ = lambda z: I(-z, [.12, .335], [.112, .096]) + .004; w = lambda x, z, g_=g_: B0 + V(*(r_(z) * np.array([math.cos(math.radians(g_) + x / r_(z)), math.sin(math.radians(g_) + x / r_(z)), 0]))) + V(0, 0, z); zc = -.176
    PB_.append((*tubo([w(.030 * math.cos(f), zc + .030 * math.sin(f)) for f in np.linspace(.2, math.pi - .2, 9)], [.0052], 5), 2)); PB_.append((*tubo([w(x, zc) for x in np.linspace(-.046, .046, 9)], [.0052], 5), 1))
peca("balde", PB_, [bro, bro2, bro3, vaz], "balde", True); peca("mancha_b", [(*bola(B0 + V(*(r * V(math.cos(a), math.sin(a), 0))) + V(0, 0, z), (.017, .017, .020), 7, 5), 0) for r, a, z in ((.098, 2.6, -.262), (.100, 4.4, -.255), (.097, .7, -.272), (.112, 5.3, -.132))], zin, "balde", True); osso_arma(B0 + V(0, 0, -.27), "balde", "arma")
# ---------------------------------------------------------------- lâmina curva curta na mão de lá; na de cá, a mão só fecha em volta da corrente
pr, lr, fr_, pr_ = pega("r", ESC, (45, 128, 190)); M.cfg["corrente"] = dict(punho=pr.tolist(), n=NE, esp=ESP, alca=.0, fundo=.335, raio=.118)
pc, la, fr, pa = pega("l", ESC, (42, 125, 190)); o0 = h("hand_l"); osso_arma(o0 + (pc - o0) / ESC, "hand_l", "lanca"); c0 = pc + solta("lanca", "l"); d = la; e1 = un(fr - d * (fr @ d)); e2 = np.cross(d, e1); q = lambda x, a=0., b=0.: c0 + d * x + e1 * a + e2 * b; pt = []
pt.append((*torno(c0, d, [(-.074, .012), (-.070, .021), (-.056, .021), (-.050, .0145), (0, .0165), (.050, .0145), (.054, .019), (.060, .019)], 9), 0)); pt.append((*tubo([q(.062, y) for y in (-.044, -.02, .02, .048)], [.009, .013, .013, .009], 7, .8), 1))
X = np.linspace(.060, .310, 16); meio = I(X, [.06, .12, .19, .26, .31], [0, .004, -.012, -.048, -.092]); w = I(X, [.06, .09, .17, .24, .29, .31], [.017, .021, .030, .028, .014, .001]); cs = I(X, [.06, .24, .31], [.0085, .007, .001]); VV = []
for x, m_, a, b in zip(X, meio, w, cs): VV += [q(x, m_ + a), q(x, m_ + a * .42, b), q(x, m_ - a * .75, b * .7), q(x, m_ - a * .75, -b * .7), q(x, m_ + a * .42, -b)]
n = len(X); F = [(i * 5 + k, i * 5 + (k + 1) % 5, i * 5 + 5 + (k + 1) % 5, i * 5 + 5 + k) for i in range(n - 1) for k in range(5)]; pt += [(np.array(VV), [f for j, f in enumerate(F) if j % 5 in (1, 2, 3)] + [tuple(range(5)), tuple(range(5 * n - 5, 5 * n))], 2), (np.array(VV), [f for j, f in enumerate(F) if j % 5 in (0, 4)], 3)]
peca("faca", pt, [cou, bro3, aco, fio_], "lanca"); osso_arma(q(.28, -.06), "lanca", "arma_l")
M.cfg["lanca"] = M.cfg["lanca_l"] = dict(o=o0.tolist(), pc=pc.tolist(), la=la.tolist(), fr=fr.tolist(), pa=pa.tolist(), cabo=-.07, ponta=.31); M.cfg["mestre"] = "l"
aparece("lanca", menos={"passinho": [0, 999]})
M.cfg.update({"pendura": ["balde"], "volta_em": {"getup": 3}, "solta_do_braco": ["saia_l", "saia_r"], "raios": {"quadril": (.116, .108), "barriga": (.118, .118), "peito": (.142, .108), "thigh_": (.092, .078), "calf_": (.084, .076), "foot_": (.068, .058), "upperarm_": (.072, .064), "lowerarm_": (.062, .056)}, "vento": {"idle": [0, .8, .1], "victory": [0, 1.0, .1], "intro": [0, 1.2, .3]}}); salva(sai)
