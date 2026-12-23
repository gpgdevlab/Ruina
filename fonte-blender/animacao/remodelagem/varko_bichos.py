"""Os bichos das skins do VARKO. O corpo, as armas e os golpes são os do lobo (varko.py); aqui ficam só cabeça, pescoço, costas, cauda e patas.
- rinoceronte (FUTURISTA): blindagem branca em gomos e o chifre aceso em brasa
- crocodilo (FERRO-VELHO): focinho comprido de cobre velho, escamas feitas de pneu e cauda grossa"""
from irmas import *
def orienta(P, F, c=None):
    """faces de um sólido quase convexo todas para fora"""
    P = np.asarray(P, float); c = P.mean(0) if c is None else np.asarray(c, float); r = []
    for f in F: q = P[list(f)]; n = np.cross(q[1] - q[0], q[2] - q[0]); r.append(tuple(f) if n @ (q.mean(0) - c) > 0 else tuple(f)[::-1])
    return P, r
def loft(S, n=14):
    """cabeça e focinho por fatias. S: (y, altura do meio, meia largura, quanto sobe, quanto desce)"""
    f_ = (np.arange(n) + .5) * 2 * math.pi / n
    P = np.vstack([[V(w * np.sign(math.cos(a)) * abs(math.cos(a)) ** .75, y, zc + (up if math.sin(a) > 0 else dn) * np.sign(math.sin(a)) * abs(math.sin(a)) ** .8) for a in f_] for y, zc, w, up, dn in S]); m = len(S); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)]; r = []
    for x in F: q = P[list(x)]; j = x[0] // n; ce = (P[j * n:j * n + n].mean(0) + P[(j + 1) * n:(j + 2) * n].mean(0)) / 2; r.append(x if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - ce) > 0 else x[::-1])
    return P, r + [tuple(range(n)) if S[0][0] < S[-1][0] else tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))[::-1 if S[0][0] < S[-1][0] else 1]]
def dois_tons(G, fn, a, b):
    """parte uma malha em dois materiais: fn(centro, normal) verdadeiro = b (barriga clara, por exemplo)"""
    P = np.asarray(G[0]); k = []
    for f in G[1]: q = P[list(f)]; k.append(bool(fn(q.mean(0), un(np.cross(q[1] - q[0], q[2] - q[0])))))
    return [(P, [f for f, x in zip(G[1], k) if not x], a), (P, [f for f, x in zip(G[1], k) if x], b)]
def abre_boca(P, grau, eixo=V(0, -.070, 1.545)):
    a = math.radians(grau); P = np.asarray(P, float); y, z = P[:, 1] - eixo[1], P[:, 2] - eixo[2]; return np.column_stack([P[:, 0], eixo[1] + y * math.cos(a) - z * math.sin(a), eixo[2] + y * math.sin(a) + z * math.cos(a)])
def espinho(p, d, n, alto, larg, comp, tomba=.35):
    """escama em pé: base larga e a ponta caída para trás. d = para trás, n = para fora"""
    d, n = un(d), un(n); l = un(np.cross(d, n)); p = np.asarray(p, float) - n * alto * .25; b = [p + l * larg * x + d * comp * y for x, y in ((1, 0), (.55, -1), (-.55, -1), (-1, 0), (-.55, 1), (.55, 1))]; c = p + n * alto * 1.25 + d * comp * tomba
    return orienta(np.array(b + [c]), [tuple(range(6))] + [(i, (i + 1) % 6, 6) for i in range(6)])
COL = lambda p: (lambda k: {b: w for b, w in zip(("pelvis", "spine_01", "spine_02", "spine_03"), k) if w > 0})([float(max(0, 1 - abs(I(p[2], [.95, 1.02, 1.09, 1.22], [0, 1, 2, 3]) - i))) for i in range(4)])      # peso macio ao longo da coluna
def olho(cola, s, pts_, m, fundo=.02):
    ol = np.array([cola(s * .20, y, z, .007) for y, z in pts_]); n = len(ol); return (*orienta(np.vstack([ol, ol - V(s * fundo, 0, 0)]), [tuple(range(n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], ol.mean(0) - V(s * fundo, 0, 0)), m)
def materiais():
    g = lambda c: bpy.data.materials["varko_" + c]; return {c: g(c) for c in ("aco", "ferrugem", "borracha", "cinza", "osso", "brasa", "pano", "lona", "forro", "couro", "faixa", "latao", "preto", "boca")}
def patas(l):
    f1 = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); return f1, np.cross(Z_, f1), h("ball_" + l) * [1, 1, 0]
def comuns(m):
    """tira o que é do lobo e o que a cabeça nova esconde"""
    tira("cauda", "unha_", "biqueira")
    for l in "lr":
        for n_ in ("sola_f", "sola_t"): D[n_ + l].data.materials[0] = m["borracha"]
def unhas_mao(m, r, comp):
    for l in "lr":
        for f in ("index", "middle", "ring", "pinky"):
            b = f + "_03_" + l; d = un(t(b) - h(b)); la = un(np.cross(d, X_)); c = un(np.cross(la, d)); q = t(b); peca("unha_%s_%s" % (f, l), tubo(cubica(q - d * .010, q + d * comp * .3 + V(0, 0, .004), q + d * comp * .7 + V(0, 0, .002), q + d * comp - V(0, 0, .008), 6), r, 6, .8, c), m, b, True)
# ---------------------------------------------------------------- RINOCERONTE
def rinoceronte(m):
    lona, aco, fer, bor, cin, oss, bra, forro, cou = (m[k] for k in ("lona", "aco", "ferrugem", "borracha", "cinza", "osso", "brasa", "forro", "couro"))
    tira("gola", "gomos"); D["casaco"].data.materials[0] = cou; D["remendo"].data.materials[0] = aco; unhas_mao(oss, [.0110, .0118, .0095, .0040], .030)
    # cabeça pesada: nuca alta, bochecha funda, focinho curto e quadrado
    cr = loft([(.110, 1.612, .072, .066, .090), (.060, 1.626, .110, .104, .130), (-.010, 1.612, .124, .096, .140), (-.080, 1.580, .118, .072, .126), (-.150, 1.548, .100, .060, .094), (-.210, 1.530, .088, .066, .062), (-.265, 1.522, .088, .074, .054), (-.308, 1.514, .082, .066, .050), (-.332, 1.506, .062, .040, .036)])
    qx = loft([(-.110, 1.452, .080, .016, .034), (-.200, 1.450, .076, .014, .040), (-.262, 1.448, .068, .014, .034), (-.296, 1.448, .048, .010, .020)]); go = loft([(-.090, 1.470, .080, .016, .024), (-.290, 1.462, .066, .016, .018)])
    peca("mascara", [(*cr, 0), (abre_boca(qx[0], 4), qx[1], 1)], [lona, aco], "head"); peca("goela", [go], bor, "head"); BM = bvh("mascara"); cola = lambda x, y, z, e=.006: (lambda q: np.array(q[0]) + np.array(q[1]) * e)(BM.find_nearest(Vector((x, y, z)))); pt = []
    # testa blindada, bochecha e aba da narina, com a borda cromada
    topo = lambda x, y, e: (lambda q: np.array(q[0]) + V(0, 0, e))(BM.ray_cast(Vector((x, y, 1.90)), Vector((0, 0, -1))))
    G = np.array([[topo(x * w, y, e) for x in np.linspace(-1, 1, 7)] for y, w, e in ((.085, .050, .006), (.040, .078, .014), (-.030, .086, .016), (-.080, .070, .016), (-.112, .046, .010))]); pt += fora_de(G, (0, 0, 1.55), .010, 0, 0, 1)
    for s in (1, -1):
        G = np.array([[cola(s * .20, y, z, e) for y in np.linspace(y0, y1, 6)] for z, e, y0, y1 in ((1.580, .012, -.045, .062), (1.535, .017, -.070, .070), (1.490, .012, -.060, .055))]); pt += fora_de(G, (0, 0, 1.56), .010, 0, 0, 1)
        pt.append(olho(cola, s, ((-.166, 1.560), (-.146, 1.584), (-.106, 1.594), (-.078, 1.586), (-.100, 1.566), (-.136, 1.554)), 2)); so = np.array([[cola(s * .20, y, z, e) for y in np.linspace(-.178, -.062, 5)] for z, e in ((1.622, .004), (1.606, .020), (1.596, .014))]); pt += fora_de(so, (0, -.1, 1.58), .008, 1, 1, 1)
        pt.append((*bola(cola(s * .20, -.300, 1.520, .001), (.010, .017, .014), 7, 5), 3))
        b = V(s * .078, .048, 1.690); o = un(V(s * .42, .16, 1.)); f = un(np.cross(o, X_)); f = f * (1 if f[1] < 0 else -1); lx = np.cross(o, f); pt.append((*bola(b + o * .055, (.034, .016, .068), 9, 7, (lx, f, o)), 0)); pt.append((*bola(b + o * .050 + f * .010, (.020, .010, .046), 8, 6, (lx, f, o)), 4))      # orelha em concha
        for y, z in ((.050, 1.525), (-.050, 1.555)): pt.append((*bola(cola(s * .20, y, z, .014), (.008, .008, .008), 6, 5), 3))
    peca("mascara_p", pt, [lona, fer, bra, bor, forro], "head")
    # chifres: base cromada, meio laranja e a ponta acesa
    def chifre(nome, C_, r, c1, c2):
        P = cubica(*C_, 19); R = I(np.linspace(0, 1, 19), np.linspace(0, 1, len(r)), r); a, b = int(18 * c1), int(18 * c2); k = [(*tubo(P[:a + 1], R[:a + 1], 9), 0), (*tubo(P[a:b + 1], R[a:b + 1] * .94, 9), 1), (*tubo(P[b:], R[b:] * .90, 9), 2)]
        for i in (0,): d = un(P[i + 1] - P[i]); k.append((*torno(P[i], d, [(-.007, R[i] * .9), (-.005, R[i] * 1.16), (.005, R[i] * 1.14), (.008, R[i] * .9)], 9), 0))
        peca(nome, k, [fer, forro, bra], "head")
    chifre("chifre_a", (V(0, -.262, 1.562), V(0, -.345, 1.650), V(0, -.415, 1.760), V(0, -.350, 1.930)), [.064, .058, .047, .032, .003], .34, .60); chifre("chifre_b", (V(0, -.150, 1.585), V(0, -.182, 1.640), V(0, -.200, 1.675), V(0, -.172, 1.735)), [.044, .037, .024, .003], .34, .66)
    # pescoço em gomos: cada anel branco cobre o começo do outro, com a junta acesa por baixo
    peca("pescoco", tubo([V(0, .010, 1.36), V(0, .005, 1.46), V(0, -.010, 1.58)], [.105, .108, .098], 12), bor, {"neck_01": .7, "head": .3}, True); ek = un(V(0, -.16, 1.))
    for k, (z, r, y, w) in enumerate(((1.352, .206, .016, {"spine_03": .85, "neck_01": .15}), (1.432, .184, .012, {"spine_03": .35, "neck_01": .65}), (1.508, .160, .008, {"neck_01": .7, "head": .3}))):
        q = [(torno((0, y, z), ek, [(0, r - .030), (.002, r), (.024, r - .002), (.052, r - .020), (.056, r - .040)], 12), 0), (torno((0, y, z), ek, [(-.022, r - .044), (-.020, r - .010), (.004, r - .008), (.006, r - .030)], 12), 1)]; peca("gomo%d" % k, [((P - [0, y, 0]) * [1., .88, 1] + [0, y, 0], F, i) for (P, F), i in q], [lona, forro], w)
    # costas: quatro placas que se cobrem de cima para baixo, com a corcova no alto
    C.tr = so_tronco("calca", "Corpo", "casaco"); pt, ow = [], []
    for z1, z0, e1, e0, g0, g1, b in ((1.408, 1.232, .062, .108, 12, 168, "spine_03"), (1.258, 1.100, .056, .092, 6, 174, {"spine_02": .7, "spine_03": .3}), (1.126, .985, .046, .076, 0, 180, {"spine_01": .7, "spine_02": .3}), (1.010, .840, .040, .072, -4, 184, "pelvis")):
        G = np.array([[tronco(g_, z1 + (z0 - z1) * u - .018 * math.cos(math.radians((g_ - 90) * 2)) * u, e1 + (e0 - e1) * u ** .7) for g_ in np.linspace(g0, g1, 13)] for u in np.linspace(0, 1, 5)]); k = fora_de(G, (0, -.03, (z0 + z1) / 2), .014, 0, 2, 0); j_ = G[-3:] + un([0, -.2, -1]) * .024; k += fora_de(j_, (0, -.03, (z0 + z1) / 2), .012, 2, 2, 2); k += [(*caixa(G[-1, i] + V(0, 0, .016) + un((G[-1, i] - [0, -.03, 0]) * [1, 1, 0]) * .010, (X_, Y_, Z_), (.009, .009, .009)), 1) for i in range(1, 12, 2)]; pt += k; ow += [b] * len(k)
        k = [(*espinho(G[2, 6], V(0, .3, -1), V(0, 1, .25), .030, .026, abs(z1 - z0) * .36, .5), 1)]; pt += k; ow += [b]
    peca("costas", pt, [lona, fer, forro], ow)
    for i, (s0, s1, e, m_) in enumerate(((-.14, .30, .018, lona), (.20, .50, .016, lona))): placa_membro("ombro_c%d" % i, "upperarm_l", s0, s1, -86, 86, e, [m_, forro], B=bvh("casaco"), frente=V(1, 0, .5), esp=.016, perfil=[.6, 1.5, 1.9, 1.7, 1.3, .9] if not i else [1.2, 1.3, 1.2, 1, .8, .6], solto={"upperarm_l": .75, "clavicle_l": .25} if not i else None)
    tira("ombro_a", "ombro_b"); BO = bvh("casaco")
    for i, (s0, s1, e) in enumerate(((-.16, .34, .030), (.18, .56, .026))): placa_membro("ombro_d%d" % i, "upperarm_r", s0, s1, -92, 92, e, [lona, forro], B=BO, frente=V(-1, 0, .5), esp=.020, perfil=[.5, 1.3, 1.7, 1.7, 1.4, 1.1] if not i else [1.1, 1.3, 1.3, 1.2, 1.0, .8], solto={"upperarm_r": .75, "clavicle_r": .25} if not i else None)
    # rabo fino com um pincel na ponta
    fios("rabo", [(cubica(V(0, .130, .955), V(0, .250, .960), V(0, .290, .820), V(0, .270, .600), 13), [.022, .020, .015, .012, .011, .024, .020, .002], 7, 1., None)], aco, osso="pelvis", linhas=6, prende=(1, .35, .10, .05, .03, .02), vento=.25, peso=1.4, ponta=(forro, .78), cai=1.4, bate=("pernas",))
    for l in "lr":      # pata de três cascos
        f1, e1, c = patas(l); peca("dedos_" + l, [(*bola(c + f1 * .022 + V(0, 0, .034), (.060, .064, .040), 12, 7, (e1, f1, Z_)), 0)], aco, "ball_" + l, True); peca("unhas_" + l, [(*bola(c + e1 * x + f1 * y + V(0, 0, .022), (.023, .024, .026), 8, 6, (e1, f1, Z_)), 0) for x, y in ((-.044, .058), (0, .078), (.044, .058))], oss, "ball_" + l)
# ---------------------------------------------------------------- CROCODILO
def crocodilo(m):
    lona, aco, cobre, bor, cin, oss, bra, creme, boca, forro, cou = (m[k] for k in ("lona", "aco", "ferrugem", "borracha", "cinza", "osso", "brasa", "faixa", "boca", "forro", "couro"))
    unhas_mao(oss, [.0100, .0095, .0065, .0012], .058)
    cr = loft([(.090, 1.580, .080, .046, .070), (.045, 1.588, .112, .062, .080), (-.030, 1.586, .118, .058, .066), (-.095, 1.574, .102, .048, .046), (-.160, 1.562, .080, .036, .030), (-.240, 1.553, .064, .029, .022), (-.330, 1.549, .054, .026, .020), (-.410, 1.549, .050, .026, .020), (-.455, 1.552, .058, .038, .022), (-.495, 1.552, .052, .034, .020), (-.515, 1.550, .034, .018, .012)])
    qx = loft([(-.020, 1.532, .104, .020, .052), (-.110, 1.534, .086, .014, .044), (-.220, 1.538, .062, .012, .034), (-.340, 1.541, .048, .010, .028), (-.430, 1.543, .046, .010, .026), (-.480, 1.545, .036, .008, .018), (-.496, 1.546, .020, .004, .008)]); go = loft([(-.050, 1.542, .090, .010, .022), (-.250, 1.540, .058, .010, .016), (-.460, 1.544, .044, .006, .012)]); AB = 20
    dente = lambda x, y, z, c, r: tubo([V(x, y, z), V(x * 1.03, y - .002, z - c * .55), V(x * 1.02, y + .002, z - c)], [r, r * .72, .0012], 6); D_ = []; larg = lambda y: I(-y, [.10, .16, .24, .33, .41, .455, .50], [.094, .074, .058, .048, .045, .052, .040])
    for s in (1, -1):
        for y, c, r in ((-.474, .066, .0190), (-.405, .044, .0160), (-.335, .062, .0190), (-.262, .046, .0165), (-.190, .054, .0180)): D_.append(dente(s * (larg(y) + .004), y, 1.548, c, r))
        for y, c, r in ((-.440, .056, .0175), (-.370, .044, .0160), (-.298, .050, .0170), (-.226, .042, .0160)): P, F = dente(s * larg(y) * .96, y, 0, -c, r); D_.append((abre_boca(P + [0, 0, 1.544], AB), F))
    peca("mascara", dois_tons(cr, lambda c, n: n[2] < -.35 and c[1] > -.085, 0, 1) + dois_tons((abre_boca(qx[0], AB), qx[1]), lambda c, n: n[2] < -.40, 0, 1), [cobre, creme], "head"); peca("dentes", D_, oss, "head"); peca("goela", [(*go, 0), (abre_boca(go[0], AB), go[1], 0), (*[(abre_boca(P, AB - 2), F) for P, F in [bola((0, -.215, 1.556), (.034, .150, .014), 10, 6)]][0], 1)], [m["preto"], boca], "head")
    BM = bvh("mascara"); cola = lambda x, y, z, e=.006: (lambda q: np.array(q[0]) + np.array(q[1]) * e)(BM.find_nearest(Vector((x, y, z)))); pt = []
    for s in (1, -1):      # olho no alto da cabeça, dentro de um calombo; narina na ponta
        c = V(s * .066, -.052, 1.640); pt.append((*bola(c, (.036, .056, .036), 10, 7), 0)); pt.append((*bola(c + V(s * .012, -.012, .002), (.028, .034, .022), 9, 6), 2)); pt.append((*bola(c + V(s * .037, -.020, .002), (.005, .007, .015), 6, 5), 3)); pt.append((*espinho(c + V(0, .010, .030), Y_, Z_, .020, .032, .050, .4), 1))
        pt.append((*bola((s * .024, -.482, 1.584), (.020, .024, .016), 8, 6), 0)); pt.append((*bola((s * .026, -.490, 1.594), (.009, .011, .009), 7, 5), 3))
        for y in (-.200, -.280, -.360): pt.append((*espinho(cola(s * .034, y, 1.64, .001), Y_, V(s * .3, 0, 1), .012, .013, .026, .2), 1))      # calombos do focinho
        for y, z in ((.040, 1.585), (.010, 1.560)): pt.append((*bola(cola(s * .20, y, z, .002), (.009, .009, .009), 6, 5), 4))
    peca("mascara_p", pt, [cobre, bor, bra, bor, cin], "head")
    # pescoço grosso: nuca de cobre e garganta clara
    pe = tubo([V(0, .010, 1.36), V(0, .012, 1.44), V(0, .012, 1.52), V(0, .005, 1.585)], [.112, .108, .106, .098], 14); peca("pescoco", dois_tons(pe, lambda c, n: n[1] < -.45, 0, 1), [cobre, creme], lambda p: (lambda k: {"spine_03": max(0., 1 - 2 * k), "neck_01": 1 - abs(2 * k - 1), "head": max(0., 2 * k - 1)})(float(np.clip((p[2] - 1.38) / .19, 0, 1))))
    # escamas de pneu: duas cristas da nuca até o quadril, com as fileiras do lado mais baixas
    C.tr = so_tronco("calca", "Corpo", "casaco"); pt, ow = [], []
    for i, (y, z, w) in enumerate(((.060, 1.640, "head"), (.106, 1.590, "head"), (.122, 1.525, {"neck_01": .7, "head": .3}), (.128, 1.465, {"neck_01": .5, "spine_03": .5}))):
        for s in (1, -1): pt.append((*espinho((s * .040, y, z), V(0, .45, -1) if i else V(0, 1, -.45), V(s * .30, 1, .45) if i else V(s * .3, .35, 1), .042 + .006 * i, .028, .040, .7), 0)); ow.append(w)
    for k, z in enumerate(np.linspace(1.392, .985, 8)):
        al = .050 - .002 * abs(k - 3)
        for a, x_, hh, lw, m_ in ((0, 13, 1., .032, 0), (1, 38, .62, .034, 1), (2, 62, .42, .034, 0)):
            for s in (1, -1): g_ = 90 + s * x_ + (0 if a else 0); p = tronco(g_, z - .012 * a, .010); f = math.radians(g_); pt.append((*espinho(p, V(0, .10, -1), V(math.cos(f), math.sin(f), .30), al * hh, lw, .036, .75), m_)); ow.append(COL(p))
    peca("costas", pt, [bor, cobre], ow)
    # cauda: grossa na raiz, achatada dos lados na ponta. É um fio com física, preso no osso da cauda, com as escamas indo junto
    K = np.array([(0, .050, .955), (0, .190, .930), (0, .340, .830), (0, .500, .700), (0, .660, .610), (0, .820, .580), (0, .960, .620), (0, 1.060, .700)]); u = np.linspace(0, 1, 22); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; L /= L[-1]; cv = np.stack([I(u, L, K[:, j]) for j in range(3)], 1)
    for _ in range(6): cv[1:-1] = (cv[:-2] + cv[1:-1] * 2 + cv[2:]) / 4
    R = I(u, [0, .10, .30, .55, .80, 1], [.088, .104, .088, .062, .038, .006]); P, F = tubo(cv, R, 12, 1.12, X_); T = np.gradient(cv, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.cross(X_, T); N = N * np.sign(N[:, 2:3]); VV, FF, uu, mm = [P], [], list(np.repeat(u, 12)), []
    for f in F: q = P[list(f)]; n_ = un(np.cross(q[1] - q[0], q[2] - q[0])); j = min(21, f[0] // 12); FF.append(f); mm.append(1 if n_ @ N[j] < -.55 else 0)
    VV = list(map(tuple, P))
    for i in range(2, 21):
        for s in ((1, -1) if i < 13 else (0,)):
            p = cv[i] + N[i] * R[i] * (.92 if s else 1.02) + X_ * s * R[i] * .46; q, g = espinho(p, T[i], N[i] + X_ * s * .35, I(i, [2, 10, 20], [.040, .050, .034]), .024 if s else .018, .026, .7); n_ = len(VV); VV += list(map(tuple, q)); FF += [tuple(a + n_ for a in f) for f in g]; uu += [u[i]] * len(q); mm += [2] * len(g)
    o = fios("cauda_c", [dict(p=cv, V=VV, F=FF, u=uu)], cobre, osso="cauda", linhas=8, prende=(1, 1, .60, .42, .32, .25, .20, .17), vento=.06, peso=2.2, cai=.5, dobra=.8); o.data.materials.append(creme); o.data.materials.append(bor); o.data.polygons.foreach_set("material_index", mm); o.data.polygons.foreach_set("use_smooth", [x < 2 for x in mm]); o.data.update()
    # o que sobrou do casacão: uma aba rasgada de cada lado, aberta atrás para a cauda passar
    def COX(p): k = float(1 - suave(.78, .98, p[2])) * .85; s = float(suave(-.08, .08, p[0])); return {"pelvis": 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
    for nome, g0, g1, sem in (("aba_e", -40, 58, 3), ("aba_d", 122, 220, 7)):
        NL, NC = 7, 9; G = []
        for q in np.linspace(0, 1, NL):
            ln = []
            for g_ in np.linspace(g0, g1, NC):
                z = 1.012 - .300 * q; o_ = V(math.cos(math.radians(g_)), math.sin(math.radians(g_)), 0); r_ = max((tronco(g_, z_, .002) - V(0, -.03, 0)) @ o_ for z_ in np.arange(max(z, .84), 1.013, .03)); ln.append(V(0, -.03, z) + o_ * (r_ + .024 * q + .008 * q * math.sin(math.radians(g_) * 8)))
            G.append(ln)
        pano(nome, G, "pelvis", COX, [1, .50, .10, .02, 0, 0, 0], folga=.008, vento=.65, bate=("tronco", "pernas"), peso=1.9, dobra=.10, dentro=.30); us = np.linspace(0, NC - 1, 41); rg = np.random.default_rng(sem); tr = np.interp(us, np.linspace(0, NC - 1, 14), rg.uniform(.62, 1., 14)); veste(nome, nome, np.tile(us, (18, 1)), np.linspace(0, 1, 18)[:, None] * tr * (NL - 1), .010, [lona, forro, cou], 0, 1, 2)
    for l in "lr":      # pata com membrana e garras compridas
        f1, e1, c = patas(l); D_ = [(*bola(c + e1 * x + f1 * y + V(0, 0, .028), (.024, .050, .028), 10, 7, (e1, f1, Z_)), 0) for x, y in ((-.044, .036), (0, .056), (.044, .036))] + [(*bola(c + f1 * .040 + V(0, 0, .016), (.054, .048, .012), 12, 6, (e1, f1, Z_)), 0)]; peca("dedos_" + l, D_, cobre, "ball_" + l, True)
        peca("unhas_" + l, [tubo(cubica(q := c + e1 * x + f1 * (y + .038) + V(0, 0, .036), q + f1 * .032 + V(0, 0, .014), q + f1 * .062 + V(0, 0, -.002), q + f1 * .080 + V(0, 0, -.034), 7), [.0135, .0125, .0085, .0015], 6) for x, y in ((-.044, .036), (0, .056), (.044, .036))], oss, "ball_" + l, True)
def monta(bicho):
    m = materiais(); comuns(m); {"rinoceronte": rinoceronte, "crocodilo": crocodilo}[bicho](m)
