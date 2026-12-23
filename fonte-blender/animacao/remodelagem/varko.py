"""VARKO, o lobo de sucata. Da referência do dono do jogo vieram o casacão largo com forro à mostra, a gola canelada, o cabelo em duas cores
jogado para trás e, no lobo, a juba clara, o manto de penas e a máscara riscada. O que já era dele ficou: lona verde, pneu no pescoço, pano
vermelho e o braço direito de sucata. O olho antigo flutuava 2 cm acima do olho de verdade e o cachecol era um chifre duro.
uso: python varko.py <varko.blend> <saida.blend>          forma humana
     python varko.py <varko_lobo.blend> <saida.blend> lobo   forma de lobo (guarda serra, corrente, marreta e garras do arquivo)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; LOBO = "lobo" in sys.argv[3:]; ER, EL = 1.42, 1.28; rg = np.random.default_rng(13)
FERRAMENTA = ("srr_", "cor_", "mar_", "gar_", "cauda")
abre(ent, "varko")
for s, l in ((1, "l"), (-1, "r")):
    if LOBO: D["pata" + l].name = "bota" + l
    else: casca("bota" + l, "bota", lambda P, o: P[:, 0] * s > 0, 0., D["bota"].data.materials[0])
tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Corpo", "botal", "botar") and not (LOBO and o.name.startswith(FERRAMENTA))], exceto=("botal", "botar"))
apoio(EL, {"upperarm": 1.08, "lowerarm": 1.04}); M.cfg["escala"]["hand_r"] = ER
pele = mat("pele", (.62, .36, .25)); pre = mat("preto", (.05, .045, .08)); cin = mat("cinza", (.72, .71, .76)); aco = mat("aco", (.42, .47, .54)); malha = mat("malha", (.07, .07, .10)); cal = mat("calca", (.32, .34, .40)); lona = mat("lona", (.30, .34, .14)); fer = mat("ferrugem", (.62, .27, .10))
bor = mat("borracha", (.07, .07, .10)); pano_ = mat("pano", (.62, .10, .09)); osso_ = mat("osso", (.82, .74, .56)); bran = mat("branco", (.88, .89, .93)); brasa = mat("brasa", (1., .38, .08), 4.); forro = mat("forro", (.72, .30, .08)); lat = mat("latao", (.78, .58, .22)); faixa = mat("faixa", (.70, .64, .52)); cou = mat("couro", (.22, .14, .10))
bra = mat("olho", (.95, .94, .92)); iri = mat("iris", (.90, .16, .05)); esc = mat("escuro", (.04, .02, .03)); sbr = mat("sobrancelha", (.07, .06, .10)); boc = mat("boca", (.42, .17, .14)); som = mat("sombra", (.34, .18, .14)); gra = mat("graxa", (.60, .12, .07))
def cor_corpo(c, d):
    if d in ("head", "neck_01") or (c[2] > 1.385 and abs(c[0]) < .115): return 0
    if d[:4] in MAO: return 3 if d[-1] == "r" else 0 if DEDO(d) else 2
    if d == "lowerarm_l": return 2 if (c - h(d)) @ un(t(d) - h(d)) > .60 * np.linalg.norm(t(d) - h(d)) else 1
    return 0 if d in ("upperarm_r", "lowerarm_r") else 1
pinta("Corpo", [pele, malha, faixa, bor], cor_corpo)
def orienta(P, F, c=None):
    """faces de um sólido quase convexo todas para fora"""
    P = np.asarray(P, float); c = P.mean(0) if c is None else np.asarray(c, float); r = []
    for f in F: q = P[list(f)]; n = np.cross(q[1] - q[0], q[2] - q[0]); r.append(tuple(f) if n @ (q.mean(0) - c) > 0 else tuple(f)[::-1])
    return P, r
# ---------------------------------------------------------------- calça larga presa na bota
TR = ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]; PE = ["pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r"]
casca("calca", "Corpo", lambda P, o: (np.isin(o, PE) | (np.isin(o, TR) & (P[:, 2] < 1.02))) & (P[:, 2] > .125) & (P[:, 2] < 1.01), lambda P: I(P[:, 2], [.13, .225, .255, .30, .40, .50, .62, .80, 1.0], [.002, .004, .030, .036, .024, .018, .022, .014, .006]), cal, apara=6)
alisa("calca", lambda P: suave(.99, .95, P[:, 2]) * suave(.235, .275, P[:, 2]), 34); BC = bvh("calca")
apaga("Corpo", (lambda P, o: np.isin(o, PE) & (P[:, 2] < .96) & (P[:, 2] > .12))(pts("Corpo"), (lambda nw: np.array(nw[0])[nw[1].argmax(1)])(matriz_pesos(D["Corpo"]))))
# ---------------------------------------------------------------- casacão de lona: aberto na frente, manga esquerda dobrada no forro e a direita rasgada
sobe = lambda l, a, P: (P - h(a + l)) @ un(t(a + l) - h(a + l)) / np.linalg.norm(t(a + l) - h(a + l)); vao = lambda z: I(z, [.98, 1.10, 1.25, 1.40], [.034, .030, .036, .062])
def corte(P, o):
    f = ~((P[:, 1] < -.03) & (np.abs(P[:, 0]) < vao(P[:, 2]))); tr = (np.isin(o, TR) | (o == "pelvis")) & (P[:, 2] > .985) & (P[:, 2] < 1.405) & f
    return tr | (o == "upperarm_l") | ((o == "lowerarm_l") & (sobe("l", "lowerarm_", P) < .56)) | ((o == "upperarm_r") & (sobe("r", "upperarm_", P) < .60))
casca("casaco", "Corpo", corte, lambda P: np.where(np.abs(P[:, 0]) > .19, .021, I(P[:, 2], [.98, 1.08, 1.25, 1.40], [.030, .038, .030, .013])), lona, apara=12); alisa("casaco", lambda P: np.ones(len(P)) * .8, 14)
C.tr = so_tronco("Corpo", "casaco"); PT = pele_de("Corpo", mistura=({"spine_03": 1.}, .1))
for s in (1, -1): peca("barra%d" % s, tubo([tronco(-90 + s * math.degrees(math.atan2(vao(z) + .010, .10)), z, .004) for z in np.linspace(.995, 1.375, 12)], [.0085], 6, .7), lat, PT)      # galão de latão na abertura
for l, a, x0, x1, r0, r1 in (("l", "lowerarm_l", .44, .60, .056, .060), ("r", "upperarm_r", .50, .62, .064, .066)):
    p, d = h(a), un(t(a) - h(a)); n = np.linalg.norm(t(a) - p); peca("dobra" + l, torno(p, d, [(x0 * n, r0 - .012), (x0 * n + .004, r0), (x1 * n - .004, r1), (x1 * n, r1 - .012)], 14), forro, a, True)
casca("remendo", "casaco", lambda P, o: (P[:, 0] < -.055) & (P[:, 2] > 1.075) & (P[:, 2] < 1.165) & (P[:, 1] > -.060) & np.isin(o, TR), .004, cou, apara=4)
# gola: um pneu em pé, com os gomos para fora
gol = lambda g_, r=0., z=0.: V((.116 + r) * math.cos(math.radians(g_)), -.020 + (.112 + r) * math.sin(math.radians(g_)), 1.424 + .032 * math.sin(math.radians(g_)) + z); PG = {"spine_03": .75, "neck_01": .25}
A_ = np.linspace(0, 2 * math.pi, 11)[:-1]; G = np.array([[gol(g_, .021 * math.cos(a), .036 * math.sin(a)) for a in A_] for g_ in np.linspace(0, 360, 37)[:-1]]); m, n = G.shape[:2]
peca("gola", (G.reshape(-1, 3), [(j * n + i, ((j + 1) % m) * n + i, ((j + 1) % m) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m) for i in range(n)]), bor, PG, True)
peca("gomos", [caixa(gol(g_, .021, k * .017), (V(-math.sin(math.radians(g_)), math.cos(math.radians(g_)), 0), Z_, V(math.cos(math.radians(g_)), math.sin(math.radians(g_)), 0)), (.0085, .015, .009)) for k in (1, -1) for g_ in np.arange(18) * 20 + (10 if k > 0 else 0)], cin, PG)
# ---------------------------------------------------------------- ombro de pneu, braço de sucata e mão de ferro
u_, a_ = "upperarm_r", "lowerarm_r"; LADO = V(-1, 0, .5); BO = bvh("casaco")
placa_membro("ombro_a", u_, -.10, .36, -86, 86, .014, [aco, fer], B=BO, frente=LADO, esp=.016, perfil=[.6, 1.5, 1.9, 1.7, 1.3, .9], solto={u_: .72, "clavicle_r": .28}); placa_membro("ombro_b", u_, .24, .50, -80, 80, .016, [fer, aco], B=BO, frente=LADO, esp=.012, perfil=[1.2, 1.3, 1.2, 1, .8, .6])
p, d = h(a_), un(t(a_) - h(a_)); n = np.linalg.norm(t(a_) - p); fo = un(np.cross(d, X_)); fo = fo * (1 if fo[2] < 0 else -1); la_ = np.cross(d, fo); la_ = la_ * (1 if la_[0] < 0 else -1); tb = lambda x, f, r: p + d * n * x + (la_ * math.cos(f) + fo * math.sin(f)) * r
pt = [(*torno(p, d, [(.06 * n, .044), (.08 * n, .057), (.34 * n, .060), (.40 * n, .053), (.52 * n, .053), (.58 * n, .057), (.90 * n, .060), (.93 * n, .050)], 10, la_), 0)] + [(*torno(p, d, [((x - .035) * n, r - .010), ((x - .028) * n, r), ((x + .028) * n, r), ((x + .035) * n, r - .010)], 10, la_), 1) for x, r in ((.15, .067), (.82, .068))]
for f, r in ((.35, .070), (1.15, .068)): pt += [(*tubo([tb(x, f, k) for x, k in ((.80, r - .012), (.62, r + .004), (.30, r + .004), (-.02, r + .006), (-.24, r + .016))], [.0135], 7), 1), (*tubo([tb(-.20, f, r + .014), tb(-.30, f, r + .020)], [.018, .019], 8), 2)]      # escapamentos que passam do cotovelo
for f in np.arange(6) * math.pi / 3 + .5: pt.append((*bola(tb(.82, f, .069), (.009, .009, .009), 6, 5), 0))
for x in (.66, .76): pt.append((*caixa(tb(x, -.55, .060), (un(np.cross(d, la_ * math.cos(-.55) + fo * math.sin(-.55))), d, la_ * math.cos(-.55) + fo * math.sin(-.55)), (.020, .0065, .008)), 3))      # frestas acesas
peca("braco_s", pt, [aco, fer, bor, brasa], a_)
PUNHO = (66, 158, 222); GARRA = (28, 62, 92); CABO = (45, 125, 190); FECHA, ABRE = (["lobo_serra", "lobo_corrente", "lobo_marreta"], ["lobo_entra", "lobo_sai", "lobo_garra"]) if LOBO else (None, None)
for l, e in (("r", ER), ("l", EL)):
    if LOBO: pega(l, e, GARRA, ABRE); pc, la, fr, pa = pega(l, e, CABO, FECHA); M.cfg.setdefault("cabo_na_palma", {})[l] = [((pc - h("hand_" + l))).tolist(), la.tolist()]
    else: pc, la, fr, pa = pega(l, e, PUNHO)
    do = -pa; hb = "hand_" + l; H0 = h(hb); km = np.linalg.norm(h("middle_01_" + l) - H0)
    if l == "r":
        pt = [(*caixa(H0 + fr * km * .56 + do * .021, (la, fr, do), (.036, km * .40, .011), .3), 0), (*caixa(H0 + fr * km * .20 + do * .024, (la, fr, do), (.030, .016, .012), .3), 1)]
        pt += [(*orienta(np.array([H0 + fr * km * .60 + do * .052] + [H0 + fr * km * .60 + do * .026 + (la * math.cos(a) * .013 + fr * math.sin(a) * .020) for a in np.arange(6) * math.pi / 3]), [(0, 1 + i, 1 + (i + 1) % 6) for i in range(6)] + [tuple(range(1, 7))]), 2)]; peca("placa_mao", pt, [aco, fer, brasa], hb)
    for f in ("index", "middle", "ring", "pinky"):
        b1, b2 = f + "_01_" + l, f + "_02_" + l; d1 = un(t(b1) - h(b1)); L1 = np.linalg.norm(t(b1) - h(b1))
        if l == "r":
            peca("no_" + f, [(*bola(h(b1) + do * .006, (.0125, .0125, .0135), 8, 6, (la, d1, do)), 0), (*caixa(h(b1) + d1 * L1 * .60 + do * .010, (la, d1, do), (.0100, L1 * .34, .0075), .3), 1)], [aco, fer], b1); d2 = un(t(b2) - h(b2)); L2 = np.linalg.norm(t(b2) - h(b2)); peca("falange_" + f, caixa(h(b2) + d2 * L2 * .5 + do * .009, (la, d2, do), (.0098, L2 * .46, .0070), .3), aco, b2)
        else: peca("no_l" + f, bola(h(b1) + do * .007, (.0110, .0110, .0115), 8, 6, (la, d1, do)), pele, {hb: .5, b1: .5}, True)
        if LOBO:
            b3 = f + "_03_" + l; d3 = un(t(b3) - h(b3)); q = t(b3); peca("unha_%s_%s" % (f, l), tubo(cubica(q - d3 * .010 + do * .002, q + d3 * .018 + do * .010, q + d3 * .040 + do * .006, q + d3 * .058 - do * .012, 7), [.0100, .0095, .0065, .0012], 6, .8, la), osso_, b3, True)
    if l == "l":      # faixa enrolada no pulso e na mão
        q, d = h("lowerarm_l"), un(t("lowerarm_l") - h("lowerarm_l")); n = np.linalg.norm(t("lowerarm_l") - q)
        peca("faixa", [torno(q, un(d + V(0, .10 * k, .10 * k)), [((x - .055) * n, r - .010), ((x - .045) * n, r), ((x + .045) * n, r - .001), ((x + .055) * n, r - .011)], 12) for x, r, k in ((.68, .044, 1), (.79, .042, -1), (.90, .039, 1))], faixa, "lowerarm_l"); peca("faixa_m", torno(H0, fr, [(km * .34, .030), (km * .38, .036), (km * .74, .040), (km * .78, .034)], 12, la), faixa, hb)
# ---------------------------------------------------------------- cinto com engrenagem, bolsa e corrente; joelhos e botas
C.tr = so_tronco("calca", "Corpo"); peca("cinto", fora_de(cinta(.950, .996, .010), V(0, -.03, .97), .013), bor, "pelvis"); p, l_, c_, o = base_local(-96, .973, .026)
peca("fivela", [(*torno(p, o, [(-.012, .026), (-.008, .033), (.006, .033), (.010, .026)], 12, l_), 0)] + [(*caixa(p + (l_ * math.cos(a) + c_ * math.sin(a)) * .036, (-l_ * math.sin(a) + c_ * math.cos(a), o, l_ * math.cos(a) + c_ * math.sin(a)), (.007, .008, .007)), 0) for a in np.arange(8) * math.pi / 4] + [(*torno(p + o * .010, o, [(0, .013), (.005, .010)], 8, l_), 1)], [lat, bor], "pelvis")
for i, (g_, w, b) in enumerate(((-146, .040, .040), (-34, .032, .034))): p, l_, c_, o = base_local(g_, .950, .036); peca("bolsa%d" % i, [(*caixa(p, (l_, c_, o), (w, b, .024)), 0), (*caixa(p + c_ * .022 + o * .009, (l_, c_, o), (w * 1.06, .019, .019)), 1), (*bola(p + o * .029 + c_ * .008, (.008, .008, .006), 6, 5), 2)], [cou, lona, lat], "pelvis")
P = [tronco(g_, z, e) for g_, z, e in ((-66, .966, .030), (-84, .905, .034), (-104, .880, .036), (-124, .905, .036), (-140, .985, .034))]; u = np.linspace(0, 1, 15); P = np.stack([I(u, np.linspace(0, 1, 5), np.array(P)[:, k]) for k in range(3)], 1)
peca("corrente", [caixa((a + b) / 2, (un(b - a), un(np.cross(b - a, Y_ if i % 2 else Z_)), un(np.cross(b - a, Z_ if i % 2 else Y_))), (np.linalg.norm(b - a) * .56, .0095 if i % 2 else .0060, .0060)) for i, (a, b) in enumerate(zip(P[:-1], P[1:]))], aco, {"pelvis": .8, "thigh_r": .2})
bota(bor, bor, aco, .24); BT = bvh("botal", "botar", "calca")
for l in "lr":
    th, ca = "thigh_" + l, "calf_" + l
    if not LOBO: D["biqueira" + l].data.materials[0] = aco
    placa_membro("joelho" + l, ca, -.13, .17, -66, 66, .008, [fer, aco] if l == "r" else [bor, cin], B=BC, esp=.014, perfil=[.6, 1.7, 2.4, 2.4, 1.6, .7], solto={ca: .55, th: .45}); anel_perna("joelho_t" + l, ca, .10, .16, .006, cou, BC)
    for i, (x, m_) in enumerate(((.66, pano_ if l == "r" else cou), (.80, cou))): anel_perna("tira_b%d%s" % (i, l), ca, x, x + .065, .010, m_, BT)
# ---------------------------------------------------------------- cabeça
TRAS = Y_; CX = CR + V(0, .004, -.004)
def alvo(g_, lx, C_): f = math.radians(g_); return CX + un(V(lx, math.cos(f), math.sin(f))) * C_
if not LOBO:
    R = C.R; w_ = lambda u: math.sqrt(max(0., 1 - (2 * u - 1) ** 2)); am = lambda u: math.sin(math.pi * min(1, max(0, u)) ** .85) ** .7
    R.remendo("sombra_", 8, 52, lambda u: .0190 * am(.14 + .78 * u) + .003 * u, lambda u: -.0130 * am(u), .0010, som); R.remendo("olho_", 10, 45, lambda u: .0102 * am(u) + .0035 * u, lambda u: -.0086 * am(u) + .002 * u, .0024, bra)
    R.remendo("iris_", 18, 32, lambda u: min(.0090, .0108 * w_(u)), lambda u: -.0084 * w_(u), .0040, iri, 11); R.remendo("cilio_p", 22.3, 27.7, lambda u: .0008 + .0044 * w_(u), lambda u: .0008 - .0044 * w_(u), .0050, esc, 7); R.remendo("olho_b", 20.8, 23.0, lambda u: .0058, lambda u: .0034, .0058, bra, 3, 2); R.remendo("cilio_", 8, 54, lambda u: .0142 * am(.16 + .72 * u) + .0060 * u, lambda u: .0078 * am(.16 + .72 * u) + .0050 * u, .0056, esc)
    R.remendo("sobrancelha_", 5, 58, lambda u: I(u, [0, .25, .72, 1], [.0215, .0275, .0385, .0320]), lambda u: I(u, [0, .25, .72, 1], [.0120, .0165, .0275, .0285]), .0060, sbr, 11)
    R.remendo("graxa_a", 27, 50, lambda u: -.0200 + .002 * u, lambda u: -.0268 + .003 * u, .0016, gra); R.remendo("graxa_b", 30, 46, lambda u: -.0330 + .002 * u, lambda u: -.0392 + .003 * u, .0016, gra)      # dois riscos de ferrugem embaixo do olho
    zb = lambda g: 1.5042 + I(g, [-26, -12, 0, 18], [.0060, .0012, -.0004, .0010]); peca("boca", [tubo([R.cola(g, zb(g), .0016) for g in np.linspace(-26, 18, 11)], [.0014, .0032, .0038, .0034, .0012], 6)], boc, "head", True)
    # cabelo preto de ponta branca: camadas jogadas para trás, dois tufos que lembram orelha de lobo e uma franja repicada
    LN = ([0, 20, 40, 55, 66, 76, 90, 105, 130, 180], [35, 37, 33, 20, 4, -13, -15, -15, -30, -40]); touca(pre, .012, LN); H = []
    def mecha(az, el, g_, C_, lx, r, sobe=.050, chato=.62):
        a, d = cranio(az, max(el, I(abs(az), *LN)), 0.); f = alvo(g_, lx, C_); H.append((cubica(a - d * .006, a + d * sobe + TRAS * .010, (a + f) / 2 + d * sobe * .75 + TRAS * .020, f, 10), [r * .62, r, r * .90, r * .55, .0020], 6, chato, None))
    for lx, L in ((0., ((0, 48, 66, .222), (0, 76, 40, .262), (180, 66, 14, .266), (180, 34, -14, .236), (180, 8, -42, .200))), (.42, ((34, 48, 54, .232), (66, 66, 27, .262), (140, 46, 0, .250), (152, 14, -30, .206))), (.95, ((58, 42, 38, .206), (90, 42, 10, .222), (118, 18, -20, .200)))):
        for s in (1, -1) if lx else (1,):
            for az, el, g_, C_ in L: mecha(s * (az + rg.uniform(-4, 4)), el, g_ + rg.uniform(-4, 4), C_ * rg.uniform(.94, 1.08), s * lx, I(lx, [0, 1], [.042, .036]) * rg.uniform(.9, 1.1))
    for s in (1, -1): a, d = cranio(s * 52, 56, 0.); H.append((cubica(a - d * .006, a + d * .045 + V(0, 0, .012), a + d * .052 + V(s * .012, .020, .070), a + V(s * .040, .050, .150), 10), [.024, .036, .034, .020, .002], 6, .55, V(0, 1, 0)))
    for az, el, fx, fz, r in ((26, 40, .012, -.046, .015), (12, 40, .000, -.058, .016), (-2, 41, -.012, -.052, .016), (-16, 41, -.016, -.034, .014), (68, 12, .006, -.080, .013), (-70, 8, -.006, -.078, .012)):
        a, d = cranio(az, el, .004); H.append((cubica(a - d * .006, a + d * .034 + V(fx * .3, 0, .012), a + d * .034 + V(fx * .8, -.004, fz * .45), a + d * .012 + V(fx, -.010, fz), 8), [r * .7, r, r * .8, .002], 5, .6, None))
    fios("cabelo", H, pre, prende=(1, .17, .060, .034, .022), bola_=CRANIO, vento=.55, ponta=(cin, .70))
else:
    q = pts("Corpo"); apaga("Corpo", (q[:, 2] > 1.462) & (np.abs(q[:, 0]) < .14)); f_ = (np.arange(14) + .5) * 2 * math.pi / 14
    def loft(S, n=14):      # S: (y, altura do meio, meia largura, quanto sobe, quanto desce)
        P = np.vstack([[V(w * np.sign(math.cos(a)) * abs(math.cos(a)) ** .75, y, zc + (up if math.sin(a) > 0 else dn) * np.sign(math.sin(a)) * abs(math.sin(a)) ** .8) for a in f_] for y, zc, w, up, dn in S]); m = len(S); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)]; r = []
        for x in F: q = P[list(x)]; j = x[0] // n; ce = (P[j * n:j * n + n].mean(0) + P[(j + 1) * n:(j + 2) * n].mean(0)) / 2; r.append(x if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - ce) > 0 else x[::-1])
        return P, r + [tuple(range(n)) if S[0][0] < S[-1][0] else tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))[::-1 if S[0][0] < S[-1][0] else 1]]
    cr = loft([(.085, 1.595, .070, .060, .070), (.050, 1.605, .096, .082, .085), (-.020, 1.612, .108, .092, .085), (-.085, 1.612, .108, .086, .070), (-.140, 1.600, .092, .066, .048), (-.170, 1.588, .070, .048, .036)])
    fo_ = loft([(-.150, 1.584, .062, .046, .030), (-.200, 1.578, .056, .040, .026), (-.290, 1.568, .047, .032, .024), (-.352, 1.562, .041, .027, .022), (-.372, 1.560, .030, .018, .015)])
    A0 = V(0, -.070, 1.545); ab = math.radians(17); giro = lambda P: np.column_stack([P[:, 0], A0[1] + (P[:, 1] - A0[1]) * math.cos(ab) - (P[:, 2] - A0[2]) * math.sin(ab), A0[2] + (P[:, 1] - A0[1]) * math.sin(ab) + (P[:, 2] - A0[2]) * math.cos(ab)])
    J = loft([(-.040, 1.545, .074, .020, .040), (-.110, 1.543, .064, .016, .034), (-.220, 1.545, .046, .012, .024), (-.310, 1.549, .036, .010, .019), (-.332, 1.551, .024, .006, .010)]); D_ = []
    for s in (1, -1):
        for y, c in ((-.346, .054), (-.298, .034), (-.254, .036), (-.214, .032)): x = I(-y, [.20, .35], [.046, .031]); D_.append(tubo([V(s * x, y, 1.552), V(s * x, y - .002, 1.546 - c)], [.0160, .0015], 6))
        for y, c in ((-.300, .046), (-.254, .032), (-.210, .030)): x = I(-y, [.19, .31], [.044, .028]); P, F = tubo([V(s * x, y, 1.548), V(s * x, y + .002, 1.556 + c)], [.0145, .0015], 6); D_.append((giro(P), F))
    peca("mascara", [(*cr, 0), (*fo_, 0), (giro(J[0]), J[1], 1)], [aco, fer], "head"); peca("dentes", D_, osso_, "head"); peca("nariz", bola((0, -.372, 1.574), (.024, .018, .017), 10, 7), bor, "head", True)
    g_ = loft([(-.050, 1.552, .060, .008, .012), (-.300, 1.552, .034, .006, .008)]); peca("goela", [(giro(g_[0]), g_[1])], pano_, "head")
    pt = []; BM = bvh("mascara"); cola = lambda x, y, z, e=.006: (lambda q: np.array(q[0]) + np.array(q[1]) * e)(BM.find_nearest(Vector((x, y, z))))
    for s in (1, -1):
        sob = np.array([[cola(s * .20, y, z, e) for y in np.linspace(-.170, -.020, 7)] for z, e in ((1.672, .006), (1.654, .020), (1.644, .012))]); pt.append((*orienta(np.vstack([sob.reshape(-1, 3), sob.reshape(-1, 3) * [.9, 1, 1]]), folha(sob, .001)[1] and [(j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1, (j + 1) * 7 + i) for j in range(2) for i in range(6)], (0, -.09, 1.62)), 0))
        E_ = lambda y, z, e: cola(s * .20, y, z, e); ol = np.array([E_(-.166, 1.592, .006), E_(-.124, 1.624, .007), E_(-.070, 1.640, .007), E_(-.040, 1.634, .006), E_(-.074, 1.604, .007), E_(-.124, 1.586, .007)]); pt.append((*orienta(np.vstack([ol, ol - V(s * .02, 0, 0)]), [tuple(range(6))] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], ol.mean(0) - V(s * .02, 0, 0)), 1))
        for y0, z0, y1, z1, r in ((-.100, 1.588, -.040, 1.556, .0075), (-.175, 1.602, -.262, 1.590, .0070)): pt.append((*tubo([cola(s * .20, y0 + (y1 - y0) * u, z0 + (z1 - z0) * u, .002) for u in np.linspace(0, 1, 6)], [r * .6, r, r, r * .3], 6, .5), 2))      # riscos vermelhos da máscara
        b = V(s * .066, .000, 1.672); o = V(s * .118, .078, 1.852); w1, w2 = V(s * .012, -.052, -.004), V(s * .016, .052, -.016); fu = V(s * .012, -.018, 0); P = np.array([b + w1, b + w2, b - fu * 1.4 + V(0, 0, .010), o, b + fu * 2.0]); pt.append((*orienta(P, [(0, 3, 4), (4, 3, 1), (1, 3, 2), (2, 3, 0)]), 0)); P2 = np.array([b + w1 * .55 + fu * 1.9 + V(0, 0, .02), b + w2 * .55 + fu * 1.9 + V(0, 0, .02), b + (o - b) * .72 + fu * .9, b + fu * 2.6 + V(0, 0, .03)]); pt.append((*orienta(P2, [(0, 2, 3), (3, 2, 1), (0, 3, 1)], b), 3))
        for y, z in ((-.020, 1.575), (.030, 1.600), (-.030, 1.690)): pt.append((*bola(cola(s * .20, y, z, .002), (.009, .009, .009), 6, 5), 0))
    peca("mascara_p", pt, [fer, brasa, pano_, bor], "head"); peca("pescoco", tubo([V(0, -.005, 1.40), V(0, -.010, 1.50), V(0, -.010, 1.58)], [.075, .070, .066], 12), bor, {"neck_01": .7, "head": .3})
    # juba: pelo curto preso por baixo e mechas compridas com física por cima
    H = []; HF = []; PJ = {"spine_03": .55, "neck_01": .45}; jub = lambda g_, r, z: V(math.cos(math.radians(g_)) * r * 1.12, -.020 + math.sin(math.radians(g_)) * r, z + .045 * math.sin(math.radians(g_)))
    for k, (r, z, n, c) in enumerate(((.118, 1.470, 20, .095), (.150, 1.435, 24, .110), (.178, 1.395, 26, .115))):
        for i in range(n):
            g_ = 360 * (i + rg.uniform(-.25, .25)) / n + k * 7; a = jub(g_, r, z); o = un(jub(g_, 1., 0) * [1, 1, 0]); m = rg.uniform(.85, 1.2) * c; H.append(tubo([a - o * .02 + V(0, 0, .02), a + o * m * .35 + V(0, .01, .012), a + o * m * .62 + V(0, .03, -m * .30), a + o * m * .66 + V(0, .05, -m * .70)], [.018, .026, .020, .002], 5, .6))
    peca("juba_b", H, bran, PJ, True)
    for r, z, n, c, k in ((.100, 1.530, 13, .200, 0), (.135, 1.490, 17, .220, 1), (.170, 1.440, 19, .215, 0)):
        for i in range(n):
            g_ = -68 + 316 * (i + .5 * k + rg.uniform(-.2, .2)) / n; a = jub(g_, r, z); o = un(jub(g_, 1., 0) * [1, 1, 0]); m = c * rg.uniform(.85, 1.15); tr_ = max(0., .35 + .65 * o[1]); HF.append((cubica(a - o * .015, a + o * m * .40 + V(0, 0, .040), a + o * m * .55 + V(0, m * .35 * tr_, .010), a + o * m * .60 + V(0, m * .60 * tr_, -m * .45), 9), [.014, .025, .024, .015, .0015], 6, .55, None))
    for az, el, g_, C_ in ((180, 74, 30, .235), (160, 56, 14, .240), (-160, 56, 14, .240), (130, 46, 4, .230), (-130, 46, 4, .230), (180, 30, -14, .232), (120, 30, -10, .220), (-120, 30, -10, .220)): f = math.radians(az); q = math.radians(el); d = V(math.sin(f) * math.cos(q), -math.cos(f) * math.cos(q), math.sin(q)); a = V(0, -.005, 1.610) + d * .095; e = alvo(g_, .5 * np.sign(round(math.sin(f), 3)), C_); HF.append((cubica(a - d * .01, a + d * .045, (a + e) / 2 + d * .040, e, 9), [.020, .030, .026, .015, .002], 6, .6, None))
    fios("juba", HF, bran, osso="spine_03", linhas=4, prende=(1, .20, .075, .045), vento=.6, ponta=(pre, .74))
    for l in "lr":      # pata: dedos grandes e unhas de osso
        f1 = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); e1 = np.cross(Z_, f1); c = h("ball_" + l) * [1, 1, 0]; D.remove(D["biqueira" + l], do_unlink=True)
        peca("dedos_" + l, [bola(c + e1 * x + f1 * y + V(0, 0, .030), (.026, .046, .030), 10, 7, (e1, f1, Z_)) for x, y in ((-.038, .040), (0, .054), (.038, .040))], bor, "ball_" + l, True); peca("unhas_" + l, [tubo(cubica(q := c + e1 * x + f1 * (y + .036) + V(0, 0, .040), q + f1 * .030 + V(0, 0, .012), q + f1 * .056 + V(0, 0, -.004), q + f1 * .070 + V(0, 0, -.036), 7), [.013, .012, .008, .0015], 6) for x, y in ((-.038, .040), (0, .054), (.038, .040))], osso_, "ball_" + l, True)
        for n_ in ("sola_f", "sola_t"): D[n_ + l].data.materials[0] = bor
    P = pts("cauda"); b_ = P[P[:, 2] > P[:, 2].max() - .05].mean(0); ch = un(b_ - P[(P[:, 2] > P[:, 2].max() - .16) & (P[:, 2] < P[:, 2].max() - .10)].mean(0)); H = []      # tufo na ponta da cauda
    for i in range(16):
        f = i * 2.4; o = un(np.cross(ch, X_)); w = X_ * math.cos(f) + o * math.sin(f); k = i / 16; a = b_ - ch * (.12 - .12 * k) + w * .018; H.append((*tubo([a, a + ch * .035 + w * .030, a + ch * .085 + w * .046, a + ch * (.140 - .02 * (i % 3)) + w * .040 + Y_ * .020], [.010, .020, .015, .0015], 5, .7), int(i > 11)))
    peca("cauda_t", H, [bran, pre], "cauda", True)
# ---------------------------------------------------------------- panos
def COX(p): k = float(1 - suave(.78, .98, p[2])) * .85; s = float(suave(-.08, .08, p[0])); return {"pelvis": 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
if not LOBO:
    NL, NC = 10, 19; C.tr = so_tronco("calca", "Corpo", "casaco"); G = []      # aba do casacão: da frente esquerda, pelas costas, até a frente do lado da câmera
    for q in np.linspace(0, 1, NL):
        ln = []
        for g_ in np.linspace(-44, 224, NC):
            z = 1.012 - .455 * q; o_ = V(math.cos(math.radians(g_)), math.sin(math.radians(g_)), 0); r_ = max((tronco(g_, z_, .002) - V(0, -.03, 0)) @ o_ for z_ in np.arange(max(z, .84), 1.013, .03)); ln.append(V(0, -.03, z) + o_ * (r_ + .022 * q + .008 * q * math.sin(math.radians(g_) * 8)))
        G.append(ln)
    pano("aba", G, "pelvis", COX, [1, .50, .10, .02, 0, 0, 0, 0, 0, 0], folga=.008, vento=.65, bate=("tronco", "pernas"), peso=1.9, dobra=.10, dentro=.30)
    us = np.linspace(0, NC - 1, 73); fim = 1 - .030 * np.abs(np.sin(us * 1.7)) - .10 * np.clip(1 - np.abs(us - 14.2) / .5, 0, 1) - .13 * np.clip(1 - np.abs(us - 8.3) / .45, 0, 1) - .07 * np.clip(1 - np.abs(us - 11.6) / .4, 0, 1)
    veste("aba", "aba", np.tile(us, (30, 1)), np.linspace(0, 1, 30)[:, None] * fim * (NL - 1), .010, [lona, forro, lat, cou], 0, 1, 1, pinta_=lambda u, q: 2 if u < .30 or u > NC - 1.30 else 3 if 12.2 < u < 14.6 and 3.6 < q < 6.2 else 0)
    M.cfg["vento"] = {"intro": [0, 1.7, .3], "victory": [0, 1.7, .3], "idle": [0, .8, 0]}
else:
    # manto de penas: lona por fora, vermelho por dentro, barra recortada; uma segunda fileira mais curta por cima
    NL, NC = 12, 13; OMB = lambda p: {"spine_03": .8, "clavicle_l": .2 * float(suave(-.12, .12, p[0])), "clavicle_r": .2 * float(1 - suave(-.12, .12, p[0]))}
    G = [[elipse(g_, 1.430 - .86 * q, I(q, [0, .22, 1], [.205, .285, .40]), I(q, [0, .22, 1], [.125, .175, .33]), -.010) for g_ in np.linspace(26, 154, NC)] for q in np.linspace(0, 1, NL)]
    pano("manto", G, "spine_03", OMB, [1, .8, .10, .015] + [0] * 8, folga=.024, vento=.60, bate=("tronco", "pernas"), peso=3.2, dobra=.45, dentro=.12)
    us = np.linspace(0, NC - 1, 97); fenda = 1 - .52 * np.clip(1 - np.abs(us / (NC - 1) - .5) / .13, 0, 1) ** .6; pena = lambda n, prof, f=0.: fenda * 1 - prof * fenda * np.abs(((us / (NC - 1) * n + f) % 1) - .5) * 2      # cada pena termina em ponta
    veste("manto", "manto", np.tile(us, (44, 1)), np.linspace(0, 1, 44)[:, None] * pena(8, .20) * (NL - 1), .010, [lona, pano_, cou], 0, 1, 1, pinta_=lambda u, q: 2 if abs((u / (NC - 1) * 8) % 1 - .5) > .44 and q > 4 else 0)
    veste("manto", "manto_c", np.tile(us, (30, 1)), np.linspace(0, 1, 30)[:, None] * pena(9, .24, .5) * (NL - 1) * .70, .010, [lona, pano_, fer], 0, 1, 2, desloca=.020, pinta_=lambda u, q: 2 if q > 5.9 else 0)
    veste("manto", "manto_d", np.tile(us, (22, 1)), np.linspace(0, 1, 22)[:, None] * pena(8, .30) * (NL - 1) * .42, .010, [cou, pano_, fer], 0, 1, 2, desloca=.038, pinta_=lambda u, q: 2 if q > 3.5 else 0)
# cachecol: volta por baixo do pneu e duas pontas de pano vermelho
if not LOBO:
    for nome, x0, x1, c, gir in (("lenco_a", -.105, -.010, .60, -1), ("lenco_b", .000, .080, .44, 1)):
        NL, NC = 11, 4; G = [[V(x0 + (x1 - x0) * u + .040 * q * gir, .098 + .044 * math.sin(q * 1.3) + .008 * math.sin(u * 3), 1.442 - c * q) for u in np.linspace(0, 1, NC)] for q in np.linspace(0, 1, NL)]
        pano(nome, G, "spine_03", lambda p: {"spine_03": 1.}, [1, .55, .10, .015] + [0] * 7, folga=.020, vento=1.0, bate=("tronco", "bracos"), peso=1.6, dobra=.12, dentro=.2)
        us = np.linspace(0, NC - 1, 13); fim = 1 - .10 * np.abs(np.sin(us * 1.9 + x0 * 9)); veste(nome, nome, np.tile(us, (28, 1)), np.linspace(0, 1, 28)[:, None] * fim * (NL - 1), .009, [pano_, forro], 0, 0, 0, pinta_=lambda u, q: 1 if 8.4 < q < 9.0 else 0)
    peca("lenco_n", [tubo([gol(g_, -.004, .030 + .010 * math.sin(math.radians(g_))) for g_ in np.linspace(-60, 240, 25)], [.010, .020, .024, .020, .010], 8, .8, Z_), bola((-.010, .108, 1.440), (.034, .022, .028), 10, 7)], pano_, PG, True)
M.cfg.update({"raios": {"quadril": (.112, .110) if not LOBO else (.145, .145), "barriga": (.122, .124) if not LOBO else (.135, .145), "peito": (.150, .115), "thigh_": (.108, .092), "calf_": (.092, .080), "foot_": (.070, .058), "upperarm_": (.074, .066), "lowerarm_": (.076, .072)}}); None if LOBO else perfil(.012); salva(sai)
