"""O COLOSSO DE FERRO, chefe de Karvan. Máquina de guerra que ainda espera ordem: tinta oliva gasta, uma lanterna no lugar do rosto, antena torta e o estandarte do comandante nas costas.
As placas caem durante a luta. Peça com nome p1_ sai na primeira perda e p2_ na segunda (o render esconde pelo nome); sem a placa do peito aparece a cabine, com o assento vazio.
Só as mãos vêm do corpo do Thor; o resto é montado osso por osso. uso: python colosso.py <thor.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; TAM = 1.40;  abre(ent, "colosso"); FICA = ("Corpo", "botal", "botar"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in FICA], exceto=FICA)
# ---------------------------------------------------------------- esqueleto: perna curta, ombro largo, braço comprido e cabeça afundada no peito. Osso e malha mudam juntos
BRACO = ("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb"); PERNA = ("thigh", "calf", "foot", "ball"); CURTA, LARGO, LONGO, AFUNDA = .73, .125, 1.08, (0, -.085, -.215)
hip = h("thigh_l")[2] * TAM; DZ = -hip * (1 - CURTA); omb = {l: h("upperarm_" + l) * TAM for l in "lr"}
def leva(b, p):
    p = np.asarray(p, float) * TAM; s = -1. if b.endswith("_r") else 1.; k = b.split("_")[0]
    if k in PERNA: return p * [1, 1, CURTA] + [s * .050, 0, 0]
    if k in BRACO: o = omb["r" if s < 0 else "l"]; return o + (p - o) * LONGO + [s * LARGO, 0, DZ - .030]
    if k == "clavicle": return p + [s * LARGO * float(suave(.02, .28, abs(p[0]))) , 0, DZ - .030 * float(suave(.02, .28, abs(p[0])))]
    if k == "head": return p + AFUNDA + V(0, 0, DZ)
    if k == "neck": return p + V(*AFUNDA) * float(suave(h("neck_01")[2] * TAM, t("neck_01")[2] * TAM, p[2])) + V(0, 0, DZ)
    return p + V(0, 0, DZ)
for n in FICA:
    o = D[n]; nm, W = matriz_pesos(o); P = pts(o); Q = np.zeros_like(P)
    for i, g in enumerate(nm):
        for j in np.nonzero(W[:, i] > 1e-4)[0]: Q[j] += W[j, i] * leva(g, P[j])
    o.data.vertices.foreach_set("co", Q.astype(np.float32).ravel()); o.data.update()
NB = {b.name: (leva(b.name, h(b.name)), leva(b.name, t(b.name))) for b in M.arm.data.bones}
bpy.context.view_layer.objects.active = M.arm; M.arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
for b in M.arm.data.edit_bones: b.use_connect = False
for b in M.arm.data.edit_bones: b.head, b.tail = [tuple(x) for x in NB[b.name]]
bpy.ops.object.mode_set(mode="OBJECT")
EM = {l: eixos_mao(l) for l in "lr"}; nm, W = matriz_pesos(D["Corpo"]); dono = np.array(nm)[W.argmax(1)]; apaga("Corpo", ~np.array([d[:4] == "hand" for d in dono])); tira("bota")
CORES = dict(tinta=(.30, .33, .20), tinta_e=(.17, .19, .13), faixa=(.80, .74, .58), ferrugem=(.44, .22, .11), aco=(.30, .31, .35), aco_e=(.13, .13, .17), escuro=(.03, .03, .05), cobre=(.62, .34, .20), couro=(.36, .18, .14), pano=(.48, .12, .14), pano_e=(.26, .07, .11))
m_ = {k: mat(k, c) for k, c in CORES.items()}; m_["luz"] = mat("luz", (1., .72, .28), 1.4); tin, tin2, fai, fer, aco, aco2, esc, cob, cou, pan, pan2, luz_ = (m_[k] for k in ("tinta", "tinta_e", "faixa", "ferrugem", "aco", "aco_e", "escuro", "cobre", "couro", "pano", "pano_e", "luz"))
pinta("Corpo", [aco, aco2], lambda c, d: 1); TT = [tin, tin2, fai, fer]
# ---------------------------------------------------------------- formas: seção de caixa de canto redondo, e placa que é um pedaço dela com a beira gasta
def quina(g_, n): c, s = math.cos(math.radians(g_)), math.sin(math.radians(g_)); return V(math.copysign(abs(c) ** (2 / n), c), math.copysign(abs(s) ** (2 / n), s))
def casco(c, ex, perfil, g0=-180, g1=180, nu=33, n=4.):
    """perfil: [(altura no eixo 3, meia medida no eixo 1, meia medida no eixo 2)]"""
    c = V(*c); ex = np.array([un(x) for x in ex]); return np.array([[c + ex[2] * z + ex[0] * a * q[0] + ex[1] * b * q[1] for q in (quina(g_, n) for g_ in np.linspace(g0, g1, nu))] for z, a, b in perfil])
def cheio(G): n = G.shape[1] - 1; P = np.vstack([G[0, :-1].mean(0), G[-1, :-1].mean(0), G[:, :-1].reshape(-1, 3)]); m = len(G); I_ = lambda j, i: 2 + j * n + i % n; F = [(I_(j, i), I_(j, i + 1), I_(j + 1, i + 1), I_(j + 1, i)) for j in range(m - 1) for i in range(n)] + [(0, I_(0, i + 1), I_(0, i)) for i in range(n)] + [(1, I_(m - 1, i), I_(m - 1, i + 1)) for i in range(n)]; return P, F
def certo(P, F):      # faces viradas para fora
    c = P.mean(0); s = sum(np.dot(np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]), P[list(f)].mean(0) - c) for f in F); return (P, F) if s > 0 else (P, [f[::-1] for f in F])
def bloco(c, ex, perfil, k=0, n=4., nu=33): return (*certo(*cheio(casco(c, ex, perfil, nu=nu, n=n))), k)
def rebites(P, r=.013, k=0): return [(*bola(p, (r, r, r), 6, 5), k) for p in P]
def beira(G, r=.011, fecha=False): L = list(G[0]) + ([] if fecha else list(G[1:, -1]) + list(G[-1, ::-1][1:]) + list(G[::-1, 0][1:])); return tubo(L, [r], 6, .8)
def eixo_de(osso, frente=(0, -1, 0)): a, b = h(osso), t(osso); d = un(b - a); f = un(V(*frente) - d * (d @ V(*frente))); l = np.cross(d, f); return a, b, d, f, l * (1 if l[0] * a[0] > 0 else -1)
CP = V(0, .005, h("spine_03")[2]); PZ_ = h("clavicle_l")[2]; PEITO = "spine_03"; Zc = lambda k: CP[2] + (PZ_ - CP[2]) * k      # 0 na base do peito, 1 na altura dos ombros
# ---------------------------------------------------------------- bacia e cintura sanfonada
PV = h("pelvis"); peca("bacia", [bloco(PV + V(0, .01, -.03), (X_, Y_, Z_), [(-.115, .13, .10), (-.075, .20, .145), (.035, .215, .155), (.075, .17, .125)], 0)] + [(*torno(PV + V(s * .205, .0, -.045), (s, 0, 0), [(-.02, .001), (-.02, .085), (.035, .085), (.045, .060), (.045, .001)], 14), 1) for s in (-1, 1)], [aco, aco2], "pelvis", True)
z0, z1 = PV[2] + .035, Zc(.10); H = []; HW = []
for i in range(5): k = (i + .5) / 5; z = z0 + (z1 - z0) * k; r = .150 + .022 * k; H.append(bloco((0, .012, z), (X_, Y_, Z_), [(-.030, r * .86, r * .72), (-.012, r * 1.06, r * .90), (.012, r * 1.06, r * .90), (.030, r * .86, r * .72)], i % 2, 3.)); HW.append({"pelvis": max(0, .8 - k * 1.6), "spine_01": .2 + .6 * (1 - abs(k - .4) * 2), "spine_02": max(0, k * 1.3 - .35), "spine_03": max(0, k * 1.6 - .9)})
peca("cintura", H, [aco2, esc], HW, True)
for s in (-1, 1): peca("macaco%d" % s, [(*tubo([(s * .165, -.085, z0 - .01), (s * .175, -.100, z0 + (z1 - z0) * .62)], [.026], 8), 0), (*tubo([(s * .175, -.100, z0 + (z1 - z0) * .5), (s * .185, -.115, z1 + .03)], [.015], 8), 1)], [cob, aco], lambda p: (lambda k: {"pelvis": 1 - k, PEITO: k})(float(suave(z0, z1, p[2]))))
# saiote de placas: frente larga, lados e costas, presos na bacia
def saiote(nome, g0, g1, comp, larga):
    G = np.array([[elipse(g_, PV[2] + .005 - comp * q * (1 - larga * abs(2 * (g_ - g0) / (g1 - g0) - 1) ** 3), .232 + .050 * q, .178 + .060 * q, .012) for g_ in np.linspace(g0, g1, 9)] for q in np.linspace(0, 1, 6)])
    PL = lambda k_: lambda p: (lambda k: {"pelvis": 1 - k, **({"thigh_l": k} if k_ > 0 else {"thigh_r": k} if k_ < 0 else {"thigh_l": k * .5, "thigh_r": k * .5})})(float(suave(PV[2], PV[2] - .24, p[2])) * (.55 if k_ else .30)); md = (g0 + g1) / 2; lado = 0 if abs(abs(md) - 90) < 20 else (1 if math.cos(math.radians(md)) > 0 else -1)
    peca(nome, fora_de(G, V(0, 0, PV[2]), .016, 0, 1, 3), TT, PL(lado), True); peca(nome + "_b", [(*beira(G), 0)] + rebites([G[1, 1], G[1, -2]], .013, 1), [fer, aco], PL(lado), True)
saiote("saio_f", -118, -62, .235, .25); saiote("saio_t", 62, 118, .200, .25); saiote("p1_saio_r", 152, 238, .255, .20); saiote("p2_saio_l", -58, 28, .255, .20)
# ---------------------------------------------------------------- tórax: gaiola escura (sempre), cabine vazia e a couraça por cima (p2)
GA = [(-.02, .190, .150), (.10, .235, .185), (.24, .262, .205), (.36, .262, .200), (.44, .215, .165), (.47, .13, .10)]; TO = CP + V(0, .020, 0); hT = (PZ_ + .070 - CP[2]) / .47
G = casco(TO, (X_, Y_, Z_), [(z * hT, a, b) for z, a, b in GA], 90 - 112, 90 + 112, 41, 3.6); peca("gaiola", fora_de(G, TO + V(0, 0, .2), .018, 0, 1, 0), [aco2, esc], PEITO, True)
peca("costelas", [(*tubo([TO + (p - TO) * [1.03, 1.03, 1] for p in casco(TO, (X_, Y_, Z_), [(z * hT, a, b)], 90 - 112, 90 + 112, 41, 3.6)[0]], [.0135], 6, .8), 0) for z, a, b in ((.05, .213, .168), (.17, .248, .195), (.30, .264, .204), (.41, .235, .182))] + [(*tubo([TO + V(s * a * 1.0, -b * .60, z * hT) for z, a, b in GA[:5]], [.020], 6), 1) for s in (-1, 1)] + [(*tubo([TO + V(s * a * .93, b * -.36, z * hT) for z, a, b in GA[:5]], [.017], 6), 0) for s in (-1, 1)], [aco, cob], PEITO, True)
AS = TO + V(0, .035, .150 * hT)      # o assento do comandante, com o cinto aberto; ninguém nele
peca("assento", [bloco(AS + V(0, .075, .100), (X_, Y_, V(0, .18, 1)), [(-.11, .085, .022), (.08, .095, .026), (.125, .070, .020)], 0), bloco(AS + V(0, -.010, -.030), (X_, Y_, Z_), [(-.025, .090, .085), (.025, .095, .090)], 0), (*tubo([AS + V(-.045, .050, .17), AS + V(-.050, .030, .06), AS + V(-.075, -.050, .000), AS + V(-.085, -.105, -.055)], [.010], 6), 1), (*tubo([AS + V(.045, .050, .17), AS + V(.052, .030, .05), AS + V(.030, -.040, .004)], [.010], 6), 1)], [cou, fai], PEITO, True)
peca("painel", [bloco(TO + V(0, -.120, .062), (X_, V(0, 1, .5), Z_), [(-.045, .125, .030), (.030, .135, .034)], 0)] + [(*bola(TO + V(x, -.150, .085), (.014, .012, .014), 7, 5), 1) for x in (-.08, -.03, .05)] + [(*bola(TO + V(0, .05, .400 * hT), (.050, .050, .020), 9, 5), 1), (*tubo([TO + V(-.10, .125, .10 * hT), TO + V(-.10, .135, .33 * hT)], [.014], 6), 1)], [aco, luz_], PEITO, True)
CO = [(-.05, .205, .185), (.05, .262, .236), (.19, .302, .272), (.31, .306, .268), (.40, .272, .226), (.455, .205, .165)]
G = casco(TO, (X_, Y_, Z_), [(z * hT, a, b) for z, a, b in CO], -90 - 74, -90 + 74, 33, 3.2); fx = lambda G, i0, i1, d: np.array([[p + un((p - TO) * [1, 1, 0]) * d for p in ln[i0:i1]] for ln in G])
peca("p2_couraca", fora_de(G, TO + V(0, 0, .2), .026, 0, 1, 3), TT, PEITO, True); peca("p2_cour_b", [(*beira(G, .014), 0), (*tubo([p + un((p - TO) * [1, 1, 0]) * .012 for p in G[2]], [.012], 6), 0)] + rebites([G[j, i] + un((G[j, i] - TO) * [1, 1, 0]) * .016 for j in (1, 4) for i in (3, 9, 23, 29)], .016, 1), [fer, aco], PEITO, True)
peca("p2_faixa", fora_de(fx(G[2:5], 20, 25, .019), TO + V(0, 0, .2), .006), fai, PEITO, True); peca("p2_escotilha", [(*tubo([G[3, 16] + V(.075 * math.cos(f), -.020, .055 * math.sin(f) - .020) for f in np.linspace(0, 2 * math.pi, 15)], [.010], 6), 0), (*tubo([G[3, 16] + V(-.050, -.034, -.02), G[3, 16] + V(.050, -.034, -.02)], [.011], 6), 1)], [tin2, aco], PEITO, True)
# costas: caldeira de quina com três grades e dois escapes de boca cortada
CD = TO + V(0, .270, .245 * hT); peca("caldeira", [bloco(CD, (X_, Y_, Z_), [(-.20, .125, .075), (-.15, .165, .110), (.13, .175, .120), (.19, .130, .085)], 0)] + [(*tubo([CD + V(-.12, .118, z), CD + V(.12, .118, z)], [.013], 6), 1) for z in (-.08, -.03, .02)] + [(*tubo([CD + V(-.172, -.06, z), CD + V(-.176, .06, z)], [.012], 6), 1) for z in (-.08, -.03, .02)], [tin2, aco2], PEITO, True)
for s in (-1, 1): b0 = CD + V(s * .095, .035, .15); peca("escape%d" % s, [bloco(b0 + V(0, .020, .085), (X_, Y_, V(0, .32, 1)), [(-.10, .036, .036), (.010, .036, .036), (.016, .048, .048), (.050, .048, .048)], 0, 5., 17), bloco(b0 + V(0, .038, .136), (X_, Y_, V(0, .32, 1)), [(-.004, .033, .033), (.004, .033, .033)], 1, 5., 17)], [fer, esc], PEITO)
# antena torta, ainda ligada
AN = CD + V(.115, -.02, .16); peca("antena", [(*tubo([AN, AN + V(.004, .01, .22), AN + V(.010, .055, .34), AN + V(.012, .135, .40), AN + V(.014, .200, .385)], [.012, .010, .009, .008, .007], 6), 0), (*torno(AN, Z_, [(-.02, .030), (.03, .024), (.05, .012)], 9), 1), (*tubo([AN + V(-.045, .012, .17), AN + V(.055, .010, .185)], [.007], 5), 0)], [aco, fer], PEITO); peca("antena_l", [(*bola(AN + V(.014, .205, .382), (.017, .017, .017), 8, 6), 0)], luz_, PEITO)
# ---------------------------------------------------------------- cabeça: tambor baixo com viseira; a lanterna corre num trilho e as barras protegem o vidro
HC = h("head") + V(0, -.035, .055); RH = .125; an = lambda g_, r, z: HC + V(math.cos(math.radians(g_)) * r, math.sin(math.radians(g_)) * r, z)
peca("cranio", [(*certo(*torno(HC, Z_, [(-.115, .001), (-.115, .100), (-.080, .118), (.060, .122), (.105, .100), (.128, .055), (.132, .001)], 20)), 0), (*certo(*torno(HC, Z_, [(-.150, .085), (-.105, .085)], 14)), 1)], [aco2, esc], "head", True)
arco = lambda z, r, a, b, n=25: np.array([an(g_, r, z) for g_ in np.linspace(a, b, n)])
peca("vidro", fora_de(np.array([arco(z, RH + .004, -188, 8) for z in (.030, -.022)]), HC, .008), esc, "head"); peca("lanterna", fora_de(np.array([arco(z, RH + .010, -158, -62) for z in (.024, .004, -.016)]), HC, .010), luz_, "head", True)
peca("grade", [(*tubo([an(g_, RH + .016, .040), an(g_, RH + .020, .004), an(g_, RH + .016, -.034)], [.0075], 5), 0) for g_ in (-176, -148, -120, -90, -60, -32, -4)], aco, "head")
G = np.array([[an(g_, r + .050 * max(0, math.cos(math.radians(g_ + 90))) * q, z) for g_ in np.linspace(-205, 25, 31)] for q, r, z in ((0, .004, .158), (.1, .070, .150), (.2, .118, .134), (.6, .148, .092), (1, .162, .042))]); peca("viseira", fora_de(G, HC, .018, 0, 1, 3), TT, "head", True)
G2 = np.array([[an(g_, r, z) for g_ in np.linspace(-210, 30, 31)] for r, z in ((.140, -.036), (.150, -.075), (.128, -.125))]); peca("queixo", fora_de(G2, HC, .018, 1, 1, 3), TT, "head", True)
GN = np.array([[HC + V(math.cos(math.radians(g_)) * r, .03 + math.sin(math.radians(g_)) * r * .95, z) for g_ in np.linspace(15, 165, 21)] for r, z in ((.150, .150), (.175, .06), (.190, -.06))]); peca("p2_nuca", fora_de(GN, HC, .020, 0, 1, 3), TT, {"head": .3, PEITO: .7}, True)
# ---------------------------------------------------------------- braços: junta de disco, haste dupla, e a manopla enorme no antebraço com o pistão saindo pelo cotovelo
for l, s in (("l", 1), ("r", -1)):
    a, b, d, f, e = eixo_de("upperarm_" + l); L_ = np.linalg.norm(b - a); up = "upperarm_" + l; lo = "lowerarm_" + l; cl = "clavicle_" + l
    peca("ombro" + l, [(*bola(a, (.098, .098, .098), 14, 9), 0), (*tubo([a - V(s * .13, 0, .01), a], [.062], 10), 1)], [aco, aco2], [up, {cl: .5, PEITO: .5}], True)
    peca("braco" + l, [bloco(a + d * L_ * .55, (e, f, d), [(-L_ * .42, .046, .052), (-L_ * .30, .066, .070), (L_ * .22, .062, .066), (L_ * .36, .044, .050)], 0), (*tubo([a + d * L_ * .12 - f * .066, b - f * .060 - d * .02], [.019], 8), 1)], [aco2, cob], up, True)
    peca("cotov" + l, [(*torno(b, e, [(-.085, .001), (-.085, .050), (-.070, .066), (.070, .066), (.085, .050), (.085, .001)], 14), 0), (*torno(b, e, [(-.095, .001), (-.095, .026), (.095, .026), (.095, .001)], 9), 1)], [aco, fer], {lo: .6, up: .4}, True)
    a2, b2, d2, f2, e2 = eixo_de(lo, (0, 0, 1)); L2 = np.linalg.norm(b2 - a2); pr = [(L2 * .10, .070, .072), (L2 * .26, .104, .104), (L2 * .62, .122, .118), (L2 * .90, .118, .112), (L2 * 1.0, .098, .094)]
    peca("ante" + l, [bloco(a2, (e2, f2, d2), [(z, x * .74, y * .74) for z, x, y in pr], 0), (*torno(b2, d2, [(-.03, .070), (.030, .070), (.040, .050)], 12), 1), (*tubo([a2 - d2 * .150, a2 + d2 * .08], [.028], 8), 2), (*torno(a2 - d2 * .15, d2, [(-.022, .001), (-.022, .042), (.012, .042), (.012, .001)], 10), 1)], [aco2, aco, cob], lo, True)
    G = casco(a2, (e2, f2, d2), pr, -180, 180, 33, 3.6); pn = "p1_" if l == "r" else "p2_"      # a manopla de cá cai antes
    peca(pn + "manopla" + l, fora_de(G, np.tile((a2 + d2 * np.array([p[0] for p in pr])[:, None])[:, None], (1, 33, 1)), .018, 0, 1, 3), TT, lo, True)
    peca(pn + "man_b" + l, [(*tubo(list(G[j] + (G[j] - (a2 + d2 * pr[j][0])) * .10), [.014], 6, .8), k) for j, k in ((1, 0), (3, 0))] + rebites([G[2, i] * 1.0 + (G[2, i] - (a2 + d2 * pr[2][0])) * .11 for i in (4, 12, 20, 28)], .017, 1), [fer, aco], lo, True)
    peca(pn + "man_f" + l, fora_de(np.array([[p + (p - (a2 + d2 * q)) * .13 for p in ln[:]] for ln, q in zip(casco(a2, (e2, f2, d2), [(L2 * .42, .113, .111), (L2 * .54, .119, .115)], -180, 180, 33, 3.6), (L2 * .42, L2 * .54))]), a2 + d2 * L2 * .48, .006), fai if l == "r" else fer, lo, True)
    # ombreira: três lâminas que descem uma por cima da outra; a de cá cai primeiro
    OC = a + V(s * .030, .005, .020); H = []; BB = []
    for j, (r, el0, el1) in enumerate(((.205, 78, 8), (.192, 26, -14), (.176, 0, -36))):
        G = np.array([[OC + V(s * math.cos(math.radians(el)) * math.cos(math.radians(az)) * r * 1.02 , math.cos(math.radians(el)) * math.sin(math.radians(az)) * r * 1.16, math.sin(math.radians(el)) * r * .98 - .012 * j) + V(-s * .045 * (el > 45) * (el - 45) / 33, 0, 0) for az in np.linspace(-104, 104, 25)] for el in np.linspace(el0, el1, 6)])
        H += fora_de(G, OC, .020, j % 2, 1, 3); BB.append((*tubo(list(G[-1]), [.013], 6, .8), 0))
        if j == 0: BB += rebites([G[3, i] * 1. + un(G[3, i] - OC) * .012 for i in (3, 12, 21)], .018, 1); FX = fora_de(np.array([[p + un(p - OC) * .014 for p in ln[8:11]] for ln in G[1:]]), OC, .006)
    OP_ = {cl: .45, up: .55}; peca("p1_ombreira" + l, H, TT, OP_, True); peca("p1_omb_b" + l, BB, [fer, aco], OP_, True); peca("p1_omb_f" + l, FX, fai, OP_, True)
    # punho de máquina: um bloco só, com quatro dedos dobrados e o polegar por fora. Não abre
    hn = "hand_" + l; fr_, la_, pa_ = EM[l]; hm = h(hn); c_ = hm + fr_ * .105 + pa_ * .018; CX = lambda x, y, z: c_ + la_ * x + fr_ * y + pa_ * z
    peca("punho" + l, [bloco(hm + fr_ * .02, (la_, pa_, fr_), [(-.06, .058, .052), (.05, .074, .064)], 0, 4., 17), bloco(CX(0, -.012, -.006), (la_, pa_, fr_), [(-.058, .080, .062), (-.036, .096, .076), (.030, .098, .078), (.052, .092, .066)], 0), bloco(CX(0, .044, -.050), (la_, pa_, fr_), [(-.070, .078, .020), (.020, .084, .026), (.030, .076, .020)], 1)], [aco2, fer], hn, True)
    peca("dedos" + l, [bloco(CX(x, .058, -.004), (la_, fr_, pa_), [(-.050, .0185, .024), (-.036, .0215, .036), (.036, .0215, .036), (.050, .0185, .026)], 0, 5., 17) for x in (-.069, -.023, .023, .069)] + [bloco(CX(x, .020, .066), (la_, pa_, fr_), [(-.040, .0175, .020), (.040, .0195, .024)], 0, 5., 17) for x in (-.069, -.023, .023, .069)] + [bloco(CX(.104, .005, .034), (pa_, la_, fr_), [(-.055, .024, .020), (.045, .026, .022)], 0, 5., 17)], aco, hn, True)
# ---------------------------------------------------------------- pernas: coxa em viga, joelho de disco, canela em sino e pé de sapata com três garras
for l, s in (("l", 1), ("r", -1)):
    th, ca, fo, ba = ("%s_%s" % (x, l) for x in ("thigh", "calf", "foot", "ball")); a, b, d, f, e = eixo_de(th); L_ = np.linalg.norm(b - a); pn = "p1_" if l == "r" else "p2_"
    peca("coxa" + l, [bloco(a, (e, f, d), [(L_ * .04, .070, .072), (L_ * .18, .088, .092), (L_ * .72, .078, .082), (L_ * .88, .056, .060)], 0), (*tubo([a + d * L_ * .10 - f * .085, b - f * .075 - d * .03], [.022], 8), 1)], [aco2, cob], th, True)
    G = casco(a, (e, f, d), [(L_ * .20, .112, .118), (L_ * .42, .122, .130), (L_ * .72, .108, .118), (L_ * .84, .090, .098)], -40, 180, 25, 3.4); peca(pn + "coxote" + l, fora_de(G, np.tile((a + d * np.array([.20, .42, .72, .84])[:, None] * L_)[:, None], (1, 25, 1)), .018, 0, 1, 3), TT, th, True); peca(pn + "cox_b" + l, [(*beira(G), 0)] + rebites([G[1, i] + un(G[1, i] - (a + d * L_ * .42)) * .012 for i in (6, 18)], .016, 1), [fer, aco], th, True)
    peca("joelho" + l, [(*torno(b, e, [(-.100, .001), (-.100, .058), (-.080, .080), (.080, .080), (.100, .058), (.100, .001)], 16), 0), (*torno(b, e, [(-.112, .001), (-.112, .030), (.112, .030), (.112, .001)], 9), 1)], [aco, fer], {th: .5, ca: .5}, True)
    a2, b2, d2, f2, e2 = eixo_de(ca); L2 = np.linalg.norm(b2 - a2); peca("canela" + l, [bloco(a2, (e2, f2, d2), [(L2 * .08, .056, .060), (L2 * .20, .074, .078), (L2 * .80, .084, .090), (L2 * .97, .070, .074)], 0), (*tubo([a2 + d2 * L2 * .18 - f2 * .085, b2 - f2 * .095 - d2 * .04], [.020], 8), 1)], [aco2, cob], ca, True)
    pr = [(L2 * .08, .086, .100), (L2 * .22, .108, .118), (L2 * .60, .126, .134), (L2 * .92, .150, .152)]; G = casco(a2, (e2, f2, d2), pr, -45, 225, 33, 3.4); peca(pn + "greva" + l, fora_de(G, np.tile((a2 + d2 * np.array([p[0] for p in pr])[:, None])[:, None], (1, 33, 1)), .018, 0, 1, 3), TT, ca, True)
    peca(pn + "gre_b" + l, [(*beira(G, .013), 0), (*tubo([p + un(p - (a2 + d2 * pr[2][0])) * .010 for p in G[2]], [.010], 6), 0)] + rebites([G[1, i] + un(G[1, i] - (a2 + d2 * pr[1][0])) * .012 for i in (8, 16, 24)], .016, 1), [fer, aco], ca, True)
    FA, BA = h(fo) * [1, 1, 0], h(ba) * [1, 1, 0]; fr = un(BA - FA); la = np.cross(Z_, fr); peca("tornoz" + l, [(*bola(h(fo), (.072, .072, .062), 12, 8), 0)], aco, fo, True)
    peca("pe_t" + l, [bloco(FA + fr * .045 + V(0, 0, .052), (la, fr, Z_), [(-.052, .140, .180), (-.026, .146, .184), (.040, .124, .148), (.082, .084, .095)], 0), bloco(FA - fr * .125 + V(0, 0, .036), (la, fr, Z_), [(-.036, .062, .050), (.034, .048, .036)], 1)], [tin2, aco2], fo, True)
    peca("pe_f" + l, [bloco(BA + fr * (.070 if k == 0 else .052) + la * k * .092 + V(0, 0, .036), (la + fr * k * .0, fr, Z_), [(-.036, .042, .118), (.014, .040, .110), (.050, .026, .062)], 0) for k in (-1, 0, 1)], [aco2], ba, True)
# ---------------------------------------------------------------- estandarte do comandante: trapo curto preso atrás dos ombros
NL, NC = 10, 7; ZT = Zc(1.0) + .060; G = [[V((-.185 + .37 * u) * (1 + .10 * q), .405 + .040 * q + .012 * math.cos(u * 9), ZT - .10 - .80 * q) for u in np.linspace(0, 1, NC)] for q in np.linspace(0, 1, NL)]
peca("travessa", [(*tubo([(-.205, .400, ZT - .095), (.205, .400, ZT - .095)], [.015], 7), 0), (*tubo([(0, .33, ZT - .10), (0, .400, ZT - .095)], [.018], 6), 0)], fer, PEITO)
pano("estandarte", G, PEITO, lambda p: {PEITO: 1.}, [1, .45, .10, .03, .01, .003, 0, 0, 0, 0], folga=.024, vento=.8, bate=("tronco", "pernas"), peso=1.7, dobra=.10, dentro=.10, inercia=.26, macio=True)
rg = np.random.default_rng(7); us = np.linspace(0, NC - 1, 49); fim = 1 - .02 - np.interp(us, np.linspace(0, NC - 1, 15), rg.uniform(0, .22, 15) * (np.arange(15) % 2 * .8 + .2))
def brasao(u, q):      # martelo dentro da chama, já quase apagado
    x, y = (u - .5) * .40, (.36 - q) * .84
    if abs(y - .05) < .034 and abs(x) < .075 or abs(x) < .018 and -.10 < y < .05: return 2
    r = math.hypot(x * 1.15, y * .82 + .01); return 2 if .130 < r < .158 and not (y > .10 and abs(x) < .03) else 1 if abs(u - .5) > .44 else 0
veste("estandarte", "estandarte", np.tile(us, (46, 1)), np.linspace(0, 1, 46)[:, None] * fim * (NL - 1), .010, [pan, pan2, fai], 0, 1, 1, desloca=.003, pinta_=brasao)
osso_arma(h("hand_r") + EM["r"][0] * .13, "hand_r")
M.cfg.update({"volta_em": {"getup": 3}, "raios": {"quadril": (.205, .160), "barriga": (.180, .160), "peito": (.265, .250), "thigh_": (.120, .110), "calf_": (.140, .130), "foot_": (.12, .08), "upperarm_": (.10, .09), "lowerarm_": (.13, .12)}, "vento": {"idle": [0, 1.0, .15], "victory": [0, 1.2, .15], "intro": [0, 1.0, .3]}}); salva(sai)
