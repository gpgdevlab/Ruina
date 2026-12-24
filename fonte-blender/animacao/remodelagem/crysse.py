"""CRYSSE, a senhora da geada. Ficam o corpo bordado, os cristais, as botas, o capuz e a glaive.
Muda: a máscara vira um visor de gelo lapidado com uma fenda acesa; a coroa cresce; o cabelo branco sai do capuz numa trança com física;
no lugar das placas duras da coxa entra um vestido aberto de cauda longa, que congela na barra; e a glaive passa pela palma e é ela que acerta.
uso: python crysse.py <crysse.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas, bmesh
from gigantes import lisa, fita
ent, sai = sys.argv[1:3]; ESC = 1.30; abre(ent, "crysse"); D["Body"].name = "Corpo"; irmas.CR = CR = V(0, -.050, 1.640); CRN = (V(0, -.045, 1.655), .120); PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"
def tira_ilhas(nome, cond):
    """apaga as peças soltas de uma malha escolhidas por cond(pontos, osso), sem perder a textura das outras"""
    o = D[nome]; P = pts(o); nm, W = matriz_pesos(o); dono = np.array(nm)[W.argmax(1)]; g = list(range(len(P)))
    def raiz(i):
        while g[i] != i: g[i] = g[g[i]]; i = g[i]
        return i
    for e in o.data.edges: g[raiz(e.vertices[0])] = raiz(e.vertices[1])
    r = np.array([raiz(i) for i in range(len(P))]); fora = np.zeros(len(P), bool)
    for k in np.unique(r): m = r == k; fora[m] = cond(P[m], dono[np.where(m)[0][0]])
    apaga(nome, fora)
tira_ilhas("Veste", lambda P, b: P[:, 2].min() < .92 or (b == "head" and P[:, 2].max() < 1.68)); tira_ilhas("Cristais", lambda P, b: b.startswith("crys_hp")); tira("Mascara")
alisa("Botas", lambda P: (P[:, 1] < -.070) & (P[:, 2] < .085), 90); alisa("Corpo", lambda P: (P[:, 1] < -.070) & (P[:, 2] < .085), 90); D["Botas"].data.polygons.foreach_set("use_smooth", [True] * len(D["Botas"].data.polygons))
for l in "lr": b0 = h("ball_" + l); f_ = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); peca("bico" + l, tubo([b0 * [1, 1, 0] + f_ * y + V(0, 0, z) for y, z in ((-.050, .050), (-.010, .042), (.040, .033), (.085, .026), (.135, .022))], [.036, .046, .043, .030, .003], 10, .74, np.cross(Z_, f_)), bpy.data.materials["crysse_metal"], "ball_" + l, True)      # bota de bico, sem dedos
C.corpo = bvh("Corpo", "Veste"); C.tr = so_tronco("Corpo", "Veste"); C.R = R = Rosto("Corpo", eixo_y=-.050, z_olho=1.655, tapa=.012); D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons))
for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = ESC
sed = mat("manto", (.05, .10, .24)); fob = mat("forro", (.015, .025, .06)); gel = mat("gelo", (.55, .80, .98)); pra = mat("prata", (.72, .76, .84)); cab = mat("cabelo", (.86, .92, .98)); csm = mat("cabelo_s", (.52, .66, .86)); esc = mat("escuro", (.02, .04, .09)); mas = mat("mascara_n", (.84, .92, 1.)); luz = mat("geada", (.45, .85, 1.), 5.)
# ---------------------------------------------------------------- máscara: gelo lapidado em facetas, bico de proa no meio e fenda acesa
A = [-70, -48, -26, -9, 0, 9, 26, 48, 70]; Z = [1.734, 1.712, 1.690, 1.672, 1.640, 1.598, 1.556, 1.512]
S_ = [[.004, .008, .012, .016, .020, .016, .012, .008, .004], [.006, .014, .020, .026, .034, .026, .020, .014, .006], [.008, .020, .028, .032, .042, .032, .028, .020, .008], [.006, .012, .010, .022, .038, .022, .010, .012, .006], [.006, .016, .014, .024, .046, .024, .014, .016, .006], [.006, .022, .026, .022, .040, .022, .026, .022, .006], [.004, .012, .020, .020, .032, .020, .020, .012, .004], [.002, .004, .008, .014, .024, .014, .008, .004, .002]]
G = np.array([[R.cola(a * (1 - .30 * max(0, (1.60 - z) / .09)), z, .006 + S_[j][i]) for i, a in enumerate(A)] for j, z in enumerate(Z)]); peca("mascara", fora_de(G, CR, .010), mas, "head"); BM = bvh("mascara")
def cola(a, z, e): f = math.radians(a); d = V(math.sin(f), -math.cos(f), 0); c = V(0, CR[1], z); x = BM.ray_cast(Vector(c + d * .4), Vector(-d)); return (np.array(x[0]) if x[0] else c + d * .11) + d * e
for s in (1, -1):      # a fenda sobe para fora; em volta, sombra: é ela que faz a luz aparecer no sprite
    peca("sombra%d" % s, fora_de([[cola(s * a, z + .012 * (a - 6) / 50 + k * (.0175 - .0060 * abs(a - 30) / 28), .0022) for a in np.linspace(5, 60, 10)] for z, k in ((1.664, 1), (1.660, 0), (1.656, -1))], CR, .003), esc, "head"); peca("fenda%d" % s, fora_de([[cola(s * a, 1.660 + .012 * (a - 6) / 50 + k * .0068 * (1 - ((a - 32) / 27) ** 2) ** .5, .0052) for a in np.linspace(6, 58, 10)] for k in (1, 0, -1)], CR, .003), luz, "head")
    peca("risca%d" % s, tubo([cola(s * a, z, .003) for a, z in ((30, 1.640), (24, 1.606), (28, 1.572), (18, 1.540))], [.0030, .0036, .0030, .0010], 5), gel, "head")
# ---------------------------------------------------------------- coroa mais alta: as pontas crescem a partir do aro
o = D["Cristais"]; P = pts(o); d_ = [max(v.groups, key=lambda g: g.weight).group if v.groups else -1 for v in o.data.vertices]; k = np.array([i >= 0 and o.vertex_groups[i].name == "crys_cr" for i in d_]); a = P[k]; f = np.clip((a[:, 2] - 1.725) / .15, 0, None); fr_ = .55 + .45 * np.clip(-a[:, 1] / .2, 0, 1); a[:, 2] += f * .105 * fr_; a[:, :2] = [0, -.05] + (a[:, :2] - [0, -.05]) * (1 + .22 * f[:, None]); P[k] = a; o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()
# ---------------------------------------------------------------- cabelo de neve: duas mechas saem do capuz pela frente e uma trança grossa desce nas costas
H = []
for s in (1, -1):
    for i, (a, L, r) in enumerate(((58, .26, .019), (68, .32, .022), (78, .27, .018))): p = R.cola(s * a, 1.560 - .012 * i, .020); o = un((p - CR) * [1, 1, 0]); H.append((cubica(p - o * .012 + V(0, 0, .030), p + o * .020 - Z_ * .05, p + o * .010 + V(s * .010, -.034, -L * .55), p + V(s * .004, -.042, -L), 12), [r * .7, r, r * 1.1, r, r * .8, r * .5, .002], 6, .62, None))
fios("mechas", H, cab, linhas=6, prende=(1, .30, .09, .035, .020, .014), vento=.6, peso=1.2, ponta=(csm, .72), bate=("tronco",), folga=.014)
p0 = V(0, .088, 1.540); TR = cubica(p0, p0 + V(0, .055, -.06), p0 + V(0, .080, -.38), p0 + V(0, .055, -.66), 16); fios("tranca", [tranca(TR, [.030, .036, .036, .032, .027, .021, .014], 8)], cab, osso="head", linhas=9, prende=(1, .42, .12, .035, .014, .008, .005, .004, .003), vento=.5, peso=1.5, bate=("tronco",), folga=.036)
T1 = un(TR[-1] - TR[-2]); peca_ = [(cubica(TR[-1] - T1 * .02, TR[-1] + T1 * .03 + V(x * .3, .004, 0), TR[-1] + T1 * .07 + V(x, .006, 0), TR[-1] + T1 * .13 + V(x * .4, 0, 0), 7), [.012, .014, .010, .002], 6, .7, None) for x in (-.020, 0, .020)]
fios("tranca_p", [dict(p=TR, V=np.vstack([tubo(*q)[0] for q in peca_]), F=[tuple(i + n * len(tubo(*peca_[0])[0]) for i in f) for n, q in enumerate(peca_) for f in tubo(*q)[1]], u=[1.] * (3 * len(tubo(*peca_[0])[0])))], csm, osso="head", linhas=9, prende=(1, .42, .12, .035, .014, .008, .005, .004, .003), vento=.5, peso=1.5, bate=("tronco",), folga=.036)
fios("aneis_t", [dict(p=TR, V=np.vstack([torno(TR[int(k * 15)], un(TR[int(k * 15) + 1] - TR[int(k * 15)]), [(-.014, .030), (-.008, .036), (.008, .036), (.014, .030)], 10)[0] for k in (.10, .92)]), F=[tuple(i + n * 40 for i in f) for n in (0, 1) for f in torno(V(0, 0, 0), Z_, [(-.014, .030), (-.008, .036), (.008, .036), (.014, .030)], 10)[1]], u=[.10] * 40 + [.92] * 40)], pra, osso="head", linhas=9, prende=(1, .42, .12, .035, .014, .008, .005, .004, .003), vento=.5, peso=1.5, bate=("tronco",), folga=.036)
# ---------------------------------------------------------------- vestido aberto: quatro panos, a cauda quase no chão, e a barra que congela em pingentes
coxas = lambda p: (lambda k, x: {PE: 1 - k, "thigh_l": k * x, "thigh_r": k * (1 - x)})(.40 * float(suave(.92, .50, p[2])), float(suave(-.10, .10, p[0]))); NLs = {}
def pingente(us, n, f0, f1, sem):
    """barra em pingentes de gelo: dentes finos de tamanhos diferentes"""
    g = np.random.default_rng(sem); x = (us - us[0]) / (us[-1] - us[0]) * n; q = np.abs(x % 1 - .5) * 2; a = g.uniform(f0, f1, n + 1)[np.minimum(x.astype(int), n)]; return 1 - a * q ** .75
for i, (nome, g0, larg, comp, NL, NC, abre_) in enumerate((("saia_l", -4, 45, .60, 10, 6, .085), ("saia_r", 184, 45, .60, 10, 6, .085), ("saia_f", -90, 21, .62, 10, 4, .070), ("cauda", 90, 54, .88, 14, 8, .150))):
    r0 = .010 if nome in ("saia_f", "cauda") else 0; G = [[elipse(g0 + larg * x * (1 + (.16 if nome == "cauda" else .04) * q), 1.030 - comp * q, .188 + r0 + abre_ * q, .150 + r0 + abre_ * (1.5 if nome == "cauda" else 1.) * q, -.022) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]
    pano(nome, G, PE, coxas, [1, .55, .16, .05, .012] + [0] * (NL - 5), folga=.024 + r0, vento=.7, bate=("tronco", "pernas"), peso=2.0, dobra=.10, dentro=.25, inercia=.18); us = np.linspace(0, NC - 1, (NC - 1) * 16 + 1); f = pingente(us, {4: 6, 6: 10, 8: 16}[NC], .05, .20, 7 + i)
    def cor(u, q, f=f, us=us, NC=NC, NL=NL):
        t_ = q / (NL - 1) / float(I(u, us, f)); b = min(u, NC - 1 - u); s = .72 + .05 * math.sin(u * 5.1) + .03 * math.sin(u * 13.7)
        if t_ > s: return 2
        return 1 if b < .16 or abs(t_ - s + .045) < .016 else 0
    veste(nome, nome, np.tile(us, (64, 1)), np.linspace(0, 1, 64)[:, None] * f * (NL - 1), .012, [sed, pra, gel, fob], 0, 3, 1, pinta_=cor)
CI = {PE: .85, S1: .15}; p, l_, c_, o = base_local(-90, 1.035, .030); peca("broche", [(*torno(p, o, [(-.012, .036), (.000, .040), (.010, .030)], 8, l_), 0), (*torno(p + o * .010, o, [(0, .026), (.014, .016), (.022, .002)], 6, l_), 1)], [pra, luz], CI)
# ---------------------------------------------------------------- glaive: passa pela palma, lâmina um pouco maior, osso próprio na lâmina
pega("l", ESC, (24, 56, 84)); pc, la, fr, pa = pega("r", ESC, (48, 128, 192)); o = D["Glaive"]; P = pts(o); c = P.mean(0); d = np.linalg.svd(P - c, full_matrices=False)[2][0]; d = d * (1 if d @ la > 0 else -1); s = (P - c) @ d; k = 1 + .45 * suave(.12, .24, np.abs(s) * (np.sign(s) == np.sign(s[np.abs(s).argmax()] if abs(s.max()) < abs(s.min()) else s.max() * (P[s.argmax(), 2] > c[2]) + s.min() * (P[s.argmax(), 2] <= c[2]))))
q = c + s[:, None] * d; P = q + (P - q) * k[:, None]; o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update(); alto = d * (1 if d[2] > 0 else -1); osso_arma(c, "hand_r", "i_glaive"); osso_arma(c + alto * .600, "i_glaive", "arma"); empunha("r", "i_glaive", c, d, pc, fr, pa, passa={"kick_front": [2, 5]}); o.vertex_groups.clear(); o.vertex_groups.new(name="i_glaive").add(list(range(len(P))), 1., "REPLACE")
M.cfg.update({"raios": {"quadril": (.140, .135), "barriga": (.128, .132), "peito": (.150, .118), "thigh_": (.108, .084), "calf_": (.082, .074), "foot_": (.066, .056), "upperarm_": (.066, .060), "lowerarm_": (.060, .054)}, "vento": {"idle": [0, .9, .1], "victory": [0, 1.7, .4], "intro": [0, 1.7, .4]}}); salva(sai)
