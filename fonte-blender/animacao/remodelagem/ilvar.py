"""ILVAR, o rastreador da aurora. A pele de um bicho escuro cobre a cabeça e os ombros, com a caveira dele por máscara e os dois chifres partidos;
túnica cruzada cor de vinho, botas altas, um arco curto com lâmina nas duas pontas e fitas claras que chegam um instante depois dele.
Corpo do Thor, ainda mais magro que o do Kobar. uso: python ilvar.py <thor.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; ESC = 1.18; abre(ent, "ilvar"); rg = np.random.default_rng(7)
FICA = ("Corpo", "cabeca", "botal", "botar"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in FICA], exceto=FICA)
OMBRO = .030      # corpo emprestado de um lutador pesado: ombro mais perto do centro, músculo alisado e tudo mais fino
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
for n in ("Corpo", "botal", "botar"): afina(n, {"upperarm": .62, "lowerarm": .70, "spine_03": .80, "spine_02": .78, "spine_01": .78, "pelvis": .84, "thigh": .76, "calf": .80, "clavicle": .80, "foot": .88, "ball": .88})
pel = mat("pelo", (.045, .034, .042)); pel2 = mat("pelo_c", (.12, .090, .10)); oss = mat("osso", (.80, .72, .58)); oss2 = mat("osso_e", (.42, .33, .27)); vaz = mat("escuro", (.02, .015, .03)); olh = mat("olho", (.55, 1., .84), 3.)
tun = mat("tunica", (.30, .06, .12)); tun2 = mat("tunica_e", (.15, .03, .07)); cal = mat("calca", (.20, .175, .18)); cou = mat("couro", (.16, .095, .07)); cou2 = mat("couro_c", (.36, .23, .15)); sol = mat("sola", (.09, .07, .07)); pele = mat("pele", (.62, .42, .32))
chi = mat("chifre", (.36, .28, .24)); aco = mat("lamina", (.62, .64, .68)); fio_ = mat("fio", (.92, .94, .96)); f1 = mat("fita", (.45, .95, .76), 1.5); f2 = mat("fita_m", (.70, .66, .95), 1.5); f3 = mat("fita_p", (.98, .52, .74), 1.5)
W_ = matriz_pesos(D["Corpo"]); apaga("Corpo", np.isin(np.array(W_[0])[W_[1].argmax(1)], ["foot_l", "foot_r", "ball_l", "ball_r"]) & (pts(D["Corpo"])[:, 2] < .16))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 5
    if DEDO(d): return 4
    if d[:4] in MAO: return 3
    if d[:5] in ("calf_", "foot_", "thigh", "pelvi"): return 2
    return 1 if d[:5] == "lower" else 0
pinta("Corpo", [tun, tun2, cal, cou, pele, pel], cor_corpo); D["cabeca"].data.materials.clear(); D["cabeca"].data.materials.append(pel)
for n in ("Corpo", "cabeca"): D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons))
C.corpo = BC = bvh("Corpo"); C.tr = so_tronco("Corpo"); PT = pele_de("Corpo"); BH = bvh("cabeca"); CR_ = V(0, -.070, 1.765)
def tufo(p, ds, nn, c, r, m, alto=1.):
    """uma mecha curta de pelo deitada: p = raiz, ds = para onde corre, nn = para fora"""
    return (*tubo([p - ds * c * .20 - nn * .002, p + ds * c * .25 + nn * .016 * alto, p + ds * c * .65 + nn * .020 * alto, p + ds * c + nn * rg.uniform(.002, .018) * alto], [r * .7, r, r * .75, .003], 5, .60), m)
# ---------------------------------------------------------------- máscara: a caveira do bicho, com focinho curto que desce em bico e as órbitas fundas
def cabeca_em(az, z):
    a = math.radians(az); d = V(math.sin(a), -math.cos(a), 0); q = BH.ray_cast(Vector(V(0, -.070, z) + d * .4), Vector(-d)); return (np.array(q[0]) if q[0] is not None else V(0, -.070, z) + d * .07), d
ZT, ZB = 1.850, 1.620; us_, vs_ = np.linspace(-1, 1, 41), np.linspace(0, 1, 34); LARG = lambda v: I(v, [0, .25, .45, .62, .78, 1], [60, 84, 88, 70, 44, 30])
RB = np.array([[(lambda pd: (pd[0] - V(0, -.070, 0)) @ pd[1])(cabeca_em(u * LARG(v), max(ZT + (ZB - ZT) * v, 1.645))) for u in us_] for v in vs_])
for _ in range(60): x_ = np.pad(RB, 1, mode="edge"); RB = (x_[:-2, 1:-1] + x_[2:, 1:-1] + x_[1:-1, :-2] + x_[1:-1, 2:]) / 4      # some o nariz e a boca de gente que há por baixo
g_ = lambda x, c, l: math.exp(-((x - c) / l) ** 2)
def masc(u, v, e=0.):
    """u: -1..1 de têmpora a têmpora; v: 0 na testa, 1 nos dentes"""
    a = math.radians(u * LARG(v)); d = V(math.sin(a), -math.cos(a), 0); q = (u + 1) * 20; w = v * 33; i, k = min(int(w), 32), min(int(q), 39); r = (RB[i, k] * (1 - q + k) + RB[i, k + 1] * (q - k)) * (1 - w + i) + (RB[i + 1, k] * (1 - q + k) + RB[i + 1, k + 1] * (q - k)) * (w - i)
    x = abs(u); foc = I(v, [0, .30, .46, .62, .80, .92, 1], [0, .002, .004, .030, .056, .056, .044]) * max(0, 1 - x) ** 1.3; sobr = .016 * g_(v, .345, .055) * g_(x, .42, .26); maca = .015 * g_(v, .60, .055) * g_(x, .66, .20); orb = -.016 * g_(v, .46, .060) * g_(x, .42, .17); vao = -.008 * g_(v, .76, .08) * g_(x, .62, .14)
    p = V(0, -.070, ZT + (ZB - ZT) * v) + d * (r + .016 + e + sobr + maca + orb + vao) + V(0, -foc, 0); p[0] *= 1 - .22 * float(suave(.60, .95, v)); p[2] -= float(suave(.93, 1, v)) * (.022 * g_(x, .44, .10) + .009 * abs(math.sin(u * 16))); return p
G = np.array([[masc(u, v) for u in us_] for v in vs_]); peca("mascara", fora_de(G, CR_, .012, 0, 1, 1), [oss, oss2], "head", True); P = pts(D["cabeca"]); apaga("cabeca", (P[:, 1] < -.115) & (P[:, 2] < 1.835) & (np.abs(P[:, 0]) < .075))
for s, l in ((1, "l"), (-1, "r")):
    # órbita: redonda, funda e escura; dentro dela, só um ponto de luz
    g = np.array([[masc(s * (.43 + .275 * r_ * math.cos(f)), .470 + .118 * r_ * math.sin(f) - .018 * r_ * math.cos(f), .0085) for f in np.linspace(0, 2 * math.pi, 21)] for r_ in (.02, .5, .85, 1)]); peca("orbita" + l, fora_de(g, CR_, .003), vaz, "head", True)
    g = np.array([[masc(s * (.400 + .085 * r_ * math.cos(f)), .478 + .030 * r_ * math.sin(f), .0125) for f in np.linspace(0, 2 * math.pi, 15)] for r_ in (.02, .6, 1)]); peca("olho_" + l, fora_de(g, CR_, .003), olh, "head", True)
    peca("narina" + l, bola(masc(s * .15, .84, .004), (.007, .007, .015), 8, 6), oss2, "head", True)
    peca("risco" + l, [tubo([masc(s * u, v, .006) for u, v in q], [.0022, .0034, .0012], 5, .5) for q in (((.62, .02), (.55, .10), (.60, .16), (.52, .24)), ((.74, .60), (.62, .68), (.58, .76)))], oss2, "head")
peca("risco_c", tubo([masc(u, v, .006) for u, v in ((-.05, .0), (.03, .10), (-.03, .19), (.02, .30))], [.0026, .0036, .0012], 5, .5), oss2, "head")
# ---------------------------------------------------------------- chifres: correm para trás rentes à cabeça e acabam partidos, um curto e um comprido
def chifre(s, fim, curva):
    a, d = cabeca_em(s * 48, 1.830); n = 26; p = cubica(a - d * .012, a + V(s * .040, -.035, .085), a + V(s * curva[0], .070, .200), a + V(s * curva[1], .230, .165), 60); k = np.linspace(0, fim * 59, n); p = np.array([[I(x, np.arange(60), p[:, i]) for i in range(3)] for x in k]); r = I(k / 59, [0, .5, 1], [.030, .024, .010]) * (1 + .055 * np.sin(np.arange(n) * 2.1)); ns = 10
    X, F = tubo(p, r, ns); X = np.asarray(X); d_ = un(p[-1] - p[-2]); lasca = [.030, .004, .020, -.006, .012, .034, .002, .016, -.004, .012]
    for i in range(ns): X[(n - 1) * ns + i] = X[(n - 1) * ns + i] + d_ * lasca[i]      # a ponta partida em lascas
    F = [f for f in F if len(f) == 4]; m = len(X); X = np.vstack([X, p[-1] - d_ * .012]); T = [((n - 1) * ns + i, (n - 1) * ns + (i + 1) % ns, m) for i in range(ns)]; return [(X, F, 0), (X, T, 1)]
peca("chifre_r", chifre(-1, .86, (.085, .075)), [chi, oss], "head", True); peca("chifre_l", chifre(1, .44, (.085, .090)), [chi, oss], "head", True)
# ---------------------------------------------------------------- a pele do bicho cobre a cabeça e a nuca
def couro_cab(az, el, e=0.):
    a, q = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)); x = BH.ray_cast(Vector(CR_ + d * .4), Vector(-d)); return (np.array(x[0]) if x[0] is not None else CR_ + d * .08) + d * e, d
BORDA = ([0, 50, 75, 95, 180], [42, 36, 12, -40, -52]); H = []
for el in range(84, -56, -12):
    n = max(5, int(27 * math.cos(math.radians(el))))
    for i in range(n):
        az = -180 + 360 * (i + rg.uniform(.2, .8)) / n
        if el < I(abs(az), *BORDA): continue
        p, d = couro_cab(az, el, .006); at = V(0, .9, -.35) if el > 20 else V(d[0] * .25, .35 * max(d[1], 0), -1); ds = un(at - d * (at @ d)); H.append(tufo(p, ds, d, rg.uniform(.055, .085), .019, int(rg.random() < .28), .9))
peca("pele_cab", H, [pel, pel2], "head", True)
# ---------------------------------------------------------------- túnica cruzada, com debrum, cinto de duas voltas e barra curta solta
casca("tunica", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r"]) & (P[:, 2] > .985), .010, tun, apara=12); C.tr = so_tronco("Corpo", "tunica")
X = [tronco(g_, z, .010) for g_, z in ((-52, 1.50), (-62, 1.44), (-76, 1.37), (-92, 1.30), (-108, 1.23), (-122, 1.16), (-136, 1.09), (-146, 1.04))]; peca("debrum", tubo(X, [.019], 6, .45), cou2, PT, True)
X = [tronco(g_, z, .009) for g_, z in ((-128, 1.50), (-118, 1.44), (-104, 1.375), (-94, 1.33))]; peca("debrum_b", tubo(X, [.017], 6, .45), cou2, PT, True)
CIN = {"pelvis": .6, "spine_01": .4}; AN = np.linspace(-180, 180, 41); cinta_ = lambda z0, z1, e, k=0.: np.array([[tronco(g_, z + k * math.cos(math.radians(g_)), e) for g_ in AN] for z in np.linspace(z1, z0, 4)])
peca("cinto", fora_de(cinta_(1.000, 1.058, .014), V(0, -.03, 1.03), .012), cou, CIN, True); peca("cinto_b", fora_de(cinta_(1.010, 1.034, .026, .014), V(0, -.03, 1.02), .009), cou2, CIN, True)
p, l_, c_, o_ = base_local(-104, 1.024, .040); peca("no_c", [(*bola(p, (.017, .015, .019), 10, 7, (l_, c_, o_)), 0)], oss, CIN, True)
def COX(p):
    k = float(suave(1.0, .74, p[2])) * .85; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
casca("barra_f", "Corpo", lambda P, o: np.isin(o.astype(str), ["pelvis", "thigh_l", "thigh_r", "spine_01"]) & (P[:, 2] < 1.03) & (P[:, 2] > .768 + .13 * suave(.10, .0, np.abs(P[:, 0]))), .011, tun, apara=14)      # na frente a túnica veste as coxas: pano solto ali embolava em cima da perna dobrada
for l in "lr": anel_perna("bainha" + l, "thigh_" + l, .305, .340, .013, cou2)
for nome, g0, g1, comp in (("barra_t", 14, 166, .300),):
    NL, NC = 8, 11; G = [[tronco(g_, max(1.015 - comp * q, .86), .010 + .040 * q) * V(1, 1, 0) + V(0, 0, 1.015 - comp * q) for g_ in np.linspace(g0, g1, NC)] for q in np.linspace(0, 1, NL)]
    pano(nome, G, "pelvis", COX, [1, .55, .16, .05, .02, .01, .01, .01], folga=.012, vento=.7, bate=("tronco", "pernas"), peso=2.4, dobra=.14, dentro=.25); us = np.linspace(0, NC - 1, 41); fim = 1 - .10 * np.abs(np.linspace(-1, 1, 41)) ** 2 - .035 * np.abs(np.sin(us * 1.9))
    veste(nome, nome, np.tile(us, (24, 1)), np.linspace(0, 1, 24)[:, None] * fim * (NL - 1), .009, [tun, tun2, cou2], 0, 1, 2, desloca=.004, pinta_=lambda u, q: 2 if u < .35 or u > NC - 1.35 or q > (NL - 1) * .885 else 0)
# ---------------------------------------------------------------- botas altas com pelo na boca e duas correias; braçais de couro, com uma placa de osso no braço do arco
def pelo_volta(nome, B, osso, s, e, n, c, r):
    G_, c_ = membro(B, osso, s, s + .01, -180, 180, e, n + 1, 2); d = un(t(osso) - h(osso)); peca(nome, [tufo(p + d * rg.uniform(-.008, .008), un(d + un(p - a) * .25), un(p - a), rg.uniform(.8, 1.2) * c, r, int(rg.random() < .3), .7) for p, a in zip(G_[0][:-1], c_[0][:-1])], [pel, pel2], osso, True)
for l in "lr":
    n = "bota" + l; D[n].data.materials.clear(); D[n].data.materials.append(cou); D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons)); b0 = h("ball_" + l) * [1, 1, 0]; f_ = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_)
    PB = pts(D[n]); PB = PB[PB[:, 2] < .05]; yb = (PB - b0) @ f_; y0b, y1b = yb.min(), yb.max(); q = lambda x, y, z: b0 + e_ * x + f_ * y + V(0, 0, z)
    for nome, ossinho, y0, y1, w0, w1 in (("sola_f", "ball_" + l, -.030, y1b + .004, .044, .036), ("sola_t", "foot_" + l, y0b - .004, -.022, .036, .044)):
        ys = np.linspace(y0, y1, 7); L_ = I(ys, [y0, (y0 + y1) / 2, y1], [w0 * .86, max(w0, w1), w1 * .72]); PP = [q(s * w, y, z) for z in (.006, -.034) for s, seq in ((1, zip(ys, L_)), (-1, list(zip(ys, L_))[::-1])) for y, w in seq]; m = 14
        peca(nome + l, (np.array(PP), [(i, (i + 1) % m, m + (i + 1) % m, m + i)[::-1] for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))[::-1]]), sol, ossinho)
    alisa(n, lambda P, l=l: suave(.10, .05, P[:, 2]) * suave(-.03, .02, (P - b0) @ f_), 40, .5); PB = pts(D[n]); PB = PB[(PB[:, 2] < .09) & ((PB - b0) @ f_ > -.02)]; lg = np.abs((PB - b0) @ e_).max(); cx_ = ((PB - b0) @ e_).max() + ((PB - b0) @ e_).min()
    peca("biqueira" + l, [(*bola(b0 + e_ * cx_ / 2 + f_ * (y1b * .14) + V(0, 0, .024), (lg * 1.04, y1b * .97, .046), 14, 9, (e_, f_, Z_)), 0)], cou, "ball_" + l, True)
    BT = bvh("Corpo", n); G_, c_ = membro(BT, "calf_" + l, .20, .90, -180, 180, .010, 25, 10); peca("cano" + l, fora_de(G_, c_, .008), cou, "calf_" + l, True); BT = bvh("Corpo", n, "cano" + l)
    for i, x in enumerate((.42, .74)): anel_perna("correia%d%s" % (i, l), "calf_" + l, x, x + .055, .006, cou2, BT)
    pelo_volta("pelo_b" + l, BT, "calf_" + l, .17, .008, 13, .060, .017)
    G_, c_ = membro(BC, "lowerarm_" + l, .30, .93, -180, 180, .009, 21, 6, perfil=[1.2, 1, 1, 1, 1, 1.1]); peca("braçal" + l, fora_de(G_, c_, .008), cou, "lowerarm_" + l, True); BA = bvh("Corpo", "braçal" + l)
    for i, x in enumerate((.36, .82)): G_, c_ = membro(BA, "lowerarm_" + l, x, x + .055, -180, 180, .005, 21, 3); peca("correia_a%d%s" % (i, l), fora_de(G_, c_, .007), cou2, "lowerarm_" + l, True)
placa_membro("placa_osso", "lowerarm_l", .36, .90, 10, 130, .014, [oss, oss2], bvh("Corpo", "braçall"), esp=.010, perfil=[.6, 1.1, 1.2, 1.1, 1., .6])
# ---------------------------------------------------------------- manto curto de pele: ombros vestidos no corpo e, nas costas, um pedaço solto com física
TB = {"x": [.085, .165, .250, .315], "yt": [.080, .110, .150, .170], "yf": [.085, .125, .175, .205], "zl": [1.635, 1.610, 1.530, 1.425], "zt": [1.650, 1.600, 1.500, 1.400], "zf": [1.590, 1.540, 1.470, 1.410]}; S_ = [0, .35, .7, 1.]
def ombro(g_, s): f = math.radians(g_); c, q = math.cos(f), math.sin(f); v = lambda k: I(s, S_, TB[k]); k = "t" if q > 0 else "f"; return V(c * v("x"), -.020 + q * v("y" + k), v("zl") * c * c + v("z" + k) * q * q)
CO_ = bvh("Corpo", "tunica")
def fora(p, e):
    for _ in range(3):
        q, n, _, dd = CO_.find_nearest(Vector(p)); q, n = np.array(q), np.array(n); s = (p - q) @ n
        if s >= e or dd > .12: break
        p = q + n * e
    return p
GM = np.array([[fora(ombro(g_, s), .022) for g_ in np.linspace(-180, 180, 49)] for s in np.linspace(0, 1, 11)])
for _ in range(4): Q = GM.copy(); Q[1:-1, 1:-1] = (GM[:-2, 1:-1] + GM[2:, 1:-1] + GM[1:-1, :-2] + GM[1:-1, 2:]) / 4; Q[1:-1, 0] = Q[1:-1, -1] = (GM[:-2, 0] + GM[2:, 0] + GM[1:-1, 1] + GM[1:-1, -2]) / 4; GM = Q
GM[1:] = np.array([[fora(p, .020) for p in l] for l in GM[1:]]); P0 = pele_de("Corpo", n=24, mistura=({"spine_03": 1.}, .06))
def PM(p):
    w = dict(P0(p)); k = .72 * float(suave(-.04, .10, p[1]))
    for l in "lr": x = w.get("upperarm_" + l, 0) * k; w["upperarm_" + l] = w.get("upperarm_" + l, 0) - x; w["spine_03"] = w.get("spine_03", 0) + x * .5; w["clavicle_" + l] = w.get("clavicle_" + l, 0) + x * .5
    return w
GO = np.array([GM[0] * V(k, 1, 1) + V(0, (-.035 - GM[0][:, 1:2]) * (1 - k), z) if 0 else np.stack([GM[0][:, 0] * k, -.040 + (GM[0][:, 1] + .040) * k, GM[0][:, 2] + z], 1) for k, z in ((.62, .012), (.80, .014), (1, 0))]); peca("gola", placa(GO, .010, 0), pel, {"spine_03": .5, "neck_01": .5}, True)
H = [tufo(GO[0 if j % 2 else 1][(j * 48) // 26], un((GO[2] - GO[0])[(j * 48) // 26] + V(0, 0, -.02)), un(un(GO[1][(j * 48) // 26] - V(0, -.04, GO[1][(j * 48) // 26][2])) * .5 + V(0, 0, .8)), rg.uniform(.060, .085), .020, int(rg.random() < .3)) for j in range(26)]; peca("gola_p", H, [pel, pel2], {"spine_03": .5, "neck_01": .5}, True)
peca("manto", placa(GM, .012, 0), pel, PM, True); NM = normais(GM, False); NM *= np.sign((NM * (GM - GM.mean((0, 1)))).sum()); H = []
for s, n, c, r in ((1.0, 34, .090, .024), (.80, 31, .092, .025), (.58, 27, .088, .024), (.36, 23, .080, .022), (.14, 18, .066, .020)):
    for i in range(n):
        u = ((i + rg.uniform(.2, .8)) / n) * 48; q = s * 10; a, b = int(q) if q < 10 else 9, int(u); p = GM[a, b] * (1 - q + a) + GM[a + 1, b] * (q - a) if a < 10 else GM[10, b]; nn = NM[min(10, int(round(q))), b]; ds = un(GM[min(10, a + 1), b] - GM[max(0, a - 1), b]); H.append(tufo(p, un(ds + V(0, .18, -.25)), nn, rg.uniform(.8, 1.2) * c, r, int(rg.random() < .26)))
peca("manto_p", H, [pel, pel2], PM, True)
NL, NC = 8, 11; OMB = lambda p: {"spine_03": .75, "clavicle_l": .25 * float(suave(-.12, .12, p[0])), "clavicle_r": .25 * float(1 - suave(-.12, .12, p[0]))}
G = np.array([[elipse(g_, 1.455 - .315 * q, I(q, [0, .3, 1], [.170, .205, .225]), I(q, [0, .3, 1], [.128, .158, .180]), -.015) for g_ in np.linspace(18, 162, NC)] for q in np.linspace(0, 1, NL)]); pano("costas", G, "spine_03", OMB, [1, .75, .22, .06, .02, .01, 0, 0], folga=.022, vento=.6, bate=("tronco", "bracos"), peso=2.4, dobra=.40, dentro=.15)
us = np.linspace(0, NC - 1, 49); fim = .97 - .30 * np.abs(np.linspace(-1, 1, 49)) ** 1.6 - .05 * np.abs(np.sin(us * 2.3)); veste("costas", "costas", np.tile(us, (24, 1)), np.linspace(0, 1, 24)[:, None] * fim * (NL - 1), .010, [pel, cou], 0, 1, 0, desloca=.004)
def pelo_no_pano(nome, G, L):
    """tufos deitados no pano: cada anel do tufo segue as partículas do lugar em que está, então o pelo dobra junto. L = [(coluna, linha, comprimento, raio, material)]"""
    nl, nc = G.shape[:2]; N = normais(G); N = N * np.sign((N * (G - G.mean((0, 1)) * [0, 0, 1]) * [1, 1, 0]).sum()); passo = np.linalg.norm(G[1:] - G[:-1], axis=-1).mean(); PT_, WT = [], []
    for u, q, c, r, m in L:
        w = np.array([-.10, .25, .65, 1.]); qs = q + w * c / passo; dentro_ = np.clip(qs, 0, nl - 1); WU, WQ = bases(nc, [u] * 4), bases(nl, dentro_); X = np.einsum("ki,kj,jic->kc", WU, WQ, G); n = np.einsum("ki,kj,jic->kc", WU, WQ, N); a = X + n * np.array([.002, .018, .022, rg.uniform(.004, .018)])[:, None] + V(0, 0, -1) * ((qs - dentro_) * passo)[:, None]
        v, f = tubo(a, [r * .7, r, r * .75, .003], 5, .60); PT_.append((v, f, m)); wp = np.einsum("ki,kj->kji", WU, WQ).reshape(4, -1); WT += [{j: x[j] for j in np.nonzero(x > 1e-3)[0]} for x in np.repeat(wp, 5, 0)]
    o = peca(nome, PT_, [pel, pel2], {}, True); grupos = {}
    for v, w in enumerate(WT):
        for j, x in w.items(): grupos.setdefault(j, []).append((v, float(x)))
    p = next(x for x in M.panos if x["nome"] == "costas")
    for j, k in grupos.items():
        g = o.vertex_groups.new(name="pano_costas_%d_%d" % (j // nc, j % nc))
        for v, x in k: g.add([v], x, "REPLACE")
    o["solto"] = 1; p["malhas"].append(nome)
pelo_no_pano("costas_p", G, [(u, q * I(u, us, fim) * (NL - 1), rg.uniform(.075, .11), .023, int(rg.random() < .26)) for q, n in ((.02, 11), (.22, 12), (.42, 12), (.62, 12), (.82, 12), (.97, 13)) for u in [(i + rg.uniform(.2, .8)) / n * (NC - 1) for i in range(n)]])
# ---------------------------------------------------------------- fitas da aurora: saem de baixo do manto, correm soltas e demoram a parar
def fita(p, larg, giro):
    """faixa larga que torce de leve ao longo do caminho; a face dela fica virada para a câmera"""
    n, ns = 34, 4; u = np.linspace(0, 1, n); Q = np.stack([I(u, np.linspace(0, 1, len(p)), p[:, k]) for k in range(3)], 1); X = []; T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); B0 = np.cross(T, V(1, 0, 0)); B0 /= np.linalg.norm(B0, axis=1, keepdims=True); C0 = np.cross(T, B0); f = .95 * np.sin(u * math.pi * 1.5 + giro)[:, None]; A = B0 * np.cos(f) + C0 * np.sin(f); B = np.cross(T, A); w = larg * I(u, [0, .12, .70, .90, 1], [.6, 1, .95, .55, .06])
    for i in range(n): X += [Q[i] + A[i] * w[i], Q[i] + B[i] * .005, Q[i] - A[i] * w[i], Q[i] - B[i] * .005]
    F = [(i * ns + k, i * ns + (k + 1) % ns, (i + 1) * ns + (k + 1) % ns, (i + 1) * ns + k) for i in range(n - 1) for k in range(ns)]; return dict(p=p, V=np.array(X), F=F, u=np.repeat(u, ns), m=[0 if f_[0] // ns < n * .50 else 1 if f_[0] // ns < n * .74 else 2 for f_ in F])
H = []; u_ = np.linspace(0, 1, 18)
for x, c, ab, y, g0 in ((-.095, .98, -.09, .42, 0.), (.010, 1.12, .02, .56, 1.3), (.100, .84, .10, .36, 2.4)):
    a = V(x, .130, 1.33); p = cubica(a, a + V(ab * .3, .13, -.03), a + V(ab * .8, y * .75, -c * .35), a + V(ab, y, -c * .80), 18); p[:, 1] += .060 * np.sin(u_ * 9 + g0) * u_; p[:, 2] += .045 * np.cos(u_ * 9 + g0) * u_; H.append(fita(p, .030, g0))
fios("fitas", H, [f1, f2, f3], osso="spine_03", linhas=11, prende=(1, .35, .09, .040, .022, .014, .010, .008, .006, .005, .004), vento=1.0, peso=.50, dobra=.22, cai=.8, onda=.11, bate=("tronco", "pernas"), folga=.030, cabelo="fita")
# ---------------------------------------------------------------- o arco: punho de chifre com couro e, em cada ponta, uma lâmina curva com o fio para a frente. A corda não existe fora do especial
pc, la, fr, pa = pega("r", ESC, (42, 125, 190)); o0 = h("hand_r"); osso_arma(o0 + (pc - o0) / ESC, "hand_r", "lanca"); c0 = pc + solta("lanca", "r"); d = la; e1 = un(fr - d * (fr @ d)); e2 = np.cross(d, e1); q = lambda x, a=0., b=0.: c0 + d * x + e1 * a + e2 * b
MEIO = lambda x: I(abs(x), [0, .07, .15, .24, .34, .44, .54, .62], [0, .004, .024, .018, -.034, -.104, -.160, -.166]); pt = []
xs = np.linspace(-.36, .36, 41); pt.append((*tubo([q(x, MEIO(x)) for x in xs], [I(abs(x), [0, .06, .10, .20, .36], [.0165, .0170, .0230, .0185, .0125]) for x in xs], 9, .85, e1), 0))
for x in np.arange(-.058, .059, .0165): pt.append((*torno(q(x, MEIO(x)), d, [(-.009, .0165), (-.006, .0205), (.006, .0205), (.009, .0165)], 9), 1))
for s in (1, -1):
    for x in (.085, .295): pt.append((*torno(q(s * x, MEIO(x)), un(q(s * x + .01, MEIO(x + .01)) - q(s * x - .01, MEIO(x - .01)) if s > 0 else q(s * x - .01, MEIO(x + .01)) - q(s * x + .01, MEIO(x - .01))), [(-.013, .018), (-.009, .0245), (.009, .0245), (.013, .018)], 9), 4))
    X = np.linspace(.265, .640, 16); w = I(X, [.265, .30, .36, .44, .54, .61, .640], [.016, .034, .050, .052, .038, .017, .001]); cs = I(X, [.265, .44, .640], [.014, .010, .002]); VV = []
    for x, a, b in zip(X, w, cs): m = MEIO(x) if x < .60 else MEIO(.60) + (x - .60) * 1.1; VV += [q(s * x, m + a), q(s * x, m + a * .45, b), q(s * x, m - .016 * min(1, a / .02), b * .8), q(s * x, m - .016 * min(1, a / .02), -b * .8), q(s * x, m + a * .45, -b)]
    n = len(X); F = [(i * 5 + k, i * 5 + (k + 1) % 5, i * 5 + 5 + (k + 1) % 5, i * 5 + 5 + k) for i in range(n - 1) for k in range(5)]; pt += [(np.array(VV), [f for j, f in enumerate(F) if j % 5 in (1, 2, 3)] + [tuple(range(5)), tuple(range(5 * n - 5, 5 * n))], 2), (np.array(VV), [f for j, f in enumerate(F) if j % 5 in (0, 4)], 3)]
peca("arco", pt, [chi, cou2, aco, fio_, oss], "lanca"); osso_arma(q(.56, -.12), "lanca", "arma"); osso_arma(q(-.56, -.12), "lanca", "arma_b")
M.cfg["lanca"] = dict(o=o0.tolist(), pc=pc.tolist(), la=la.tolist(), fr=fr.tolist(), pa=pa.tolist(), cabo=-.64, ponta=.64)      # o osso se chama "lanca" porque as poses saem do lanca_poses.py
o1 = h("hand_l"); pl, ll, fl, pp = pega("l", ESC, (42, 125, 190)); M.cfg["lanca_l"] = dict(o=o1.tolist(), pc=pl.tolist(), la=ll.tolist(), fr=fl.tolist(), pa=pp.tolist())
aparece("lanca", menos={"passinho": [0, 999]})
M.cfg.update({"solta_do_braco": ["barra_t"], "raios": {"quadril": (.145, .135), "barriga": (.128, .128), "peito": (.155, .115), "thigh_": (.112, .086), "calf_": (.088, .078), "foot_": (.070, .058), "upperarm_": (.076, .068), "lowerarm_": (.064, .058)}, "vento": {"idle": [0, 1.0, .1], "victory": [0, .95, .1], "intro": [0, 1.3, .3]}}); perfil(); salva(sai)
