"""VESPERA, a mariposa do eclipse. Ficam as asas pintadas, a quitina gravada, as antenas de pena e os esporões.
Muda: a máscara ganha olhos de eclipse (disco escuro com a borda acesa) e uma lua na testa; juba de penugem com física em volta do pescoço;
antenas que balançam; pétalas duras viram uma saia de seda com o mesmo desenho das asas; mãos no tamanho certo, com garras.
uso: python vespera.py <vespera.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita
ent, sai = sys.argv[1:3]; ESC = 1.36; abre(ent, "vespera"); D["Body"].name = "Corpo"; irmas.CR = CR = V(0, -.050, 1.590); CRN = (V(0, -.045, 1.600), .110); PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"
def alivia(nome, quanto):
    """menos vértices onde não aparece: a cor pintada e os pesos continuam"""
    o = D[nome]; m = o.modifiers.new("menos", "DECIMATE"); m.ratio = quanto; bpy.context.view_layer.objects.active = o; o.hide_set(False); bpy.ops.object.modifier_move_to_index(modifier="menos", index=0); bpy.ops.object.modifier_apply(modifier="menos")
alivia("Corpo", .30); tira("Petalas"); P = pts("Penugem"); nm, W = matriz_pesos(D["Penugem"]); dono = np.array(nm)[W.argmax(1)]; apaga("Penugem", ~np.char.startswith(dono.astype(str), "lowerarm") & ~np.char.startswith(dono.astype(str), "hand"))
D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons)); C.corpo = bvh("Corpo"); C.tr = so_tronco("Corpo"); C.R = R = Rosto("Corpo", eixo_y=-.050, z_olho=1.588, tapa=.006)
for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = ESC
pen = mat("penugem_n", (.80, .82, .92)); pes = mat("penugem_s", (.46, .46, .62)); luz = mat("luar_n", (.80, .88, 1.), 5.); esc = mat("escuro", (.02, .015, .05)); pra = mat("prata_n", (.74, .76, .86)); sed = mat("seda", (.17, .13, .36)); ros = mat("rosa", (.78, .46, .58)); cre = mat("creme", (.86, .76, .58)); fob = mat("forro", (.06, .045, .14)); gar = mat("garra", (.62, .64, .78))
# ---------------------------------------------------------------- olhos de eclipse: disco aceso atrás, disco escuro na frente, sobra uma lua fina
def disco(nome, a, z, ra, rz, e, m, incl=0., n=20):
    """disco abaulado colado na máscara: a = graus do nariz, ra em graus, rz em metros"""
    G = []
    for q in (1, .72, .40, .02):
        ln = []
        for i in range(n + 1): f = 2 * math.pi * i / n; x, y = math.cos(f) * q, math.sin(f) * q; ln.append(R.cola(a + ra * x, z + rz * y + incl * x * rz * np.sign(a), e + .012 * (1 - q * q)))
        G.append(ln)
    peca(nome, fora_de(G, CR, .003), m, "head", True)
for s in (1, -1): disco("aro%d" % s, s * 42, 1.590, 34, .0390, .0030, esc, .45); disco("lua%d" % s, s * 42, 1.590, 28, .0320, .0075, luz, .45); disco("eclipse%d" % s, s * 43, 1.5915, 15, .0170, .0130, esc, .30)
f_ = lambda a: R.cola(0, 1.655, .008) + V(math.cos(a) * .026, 0, math.sin(a) * .026); peca("lua_t", tubo([f_(a) for a in np.linspace(math.radians(200), math.radians(340), 11)], [.0012, .0062, .0084, .0062, .0012], 6), luz, "head", True)
# ---------------------------------------------------------------- antenas: a mesma malha, um pouco maior, agora balançando pela raiz
o = D["Antenas"]; P = pts(o); F = [tuple(f.vertices) for f in o.data.polygons]; MC = []
for s in (1, -1):
    ids = np.where(P[:, 0] * s > 0)[0]; Q = P[ids]; raiz = Q[Q[:, 2].argmin()]; raiz = Q[np.linalg.norm(Q - raiz, axis=1) < .012].mean(0); d = np.linalg.norm(Q - raiz, axis=1); u = d / d.max(); g = np.array([Q[np.abs(u - k) < .07].mean(0) for k in np.linspace(0, 1, 9)]); Q2 = raiz + (Q - raiz) * 1.12; mp = {int(a): b for b, a in enumerate(ids)}; MC.append(dict(p=raiz + (g - raiz) * 1.12, V=Q2, F=[tuple(mp[i] for i in f) for f in F if all(i in mp for i in f)], u=u))
tira("Antenas"); fios("antenas", MC, pen, linhas=7, prende=(1, .80, .42, .24, .16, .11, .08), vento=.5, peso=.45, cai=.6, dobra=.9)
# ---------------------------------------------------------------- juba: três voltas de tufos, escuros embaixo e claros em cima
rg = np.random.default_rng(6); TU = [[], []]
for k, (z, rx, ry, L, n, r) in enumerate(((1.395, .150, .112, .150, 30, .020), (1.425, .118, .096, .130, 26, .019), (1.450, .086, .080, .105, 22, .017))):
    for i in range(n):
        g_ = 360 * (i + .5 * (k % 2)) / n + rg.uniform(-5, 5); a = elipse(g_, z + .012 * math.sin(math.radians(g_)), rx, ry, -.018); o_ = un(a * [1, 1, 0] - [0, -.018, 0]); l_ = L * rg.uniform(.78, 1.18) * (1.15 if -140 < g_ - 360 * (g_ > 180) < -40 else 1.); TU[k % 2].append((cubica(a - o_ * .025, a + o_ * .040 + Z_ * .012, a + o_ * .062 - Z_ * l_ * .50, a + o_ * .040 - Z_ * l_, 8), [r * .60, r * 1.15, r * 1.05, r * .55, .001], 6, .42, np.cross(Z_, o_)))
fios("juba_a", TU[0], pen, osso=ES, linhas=5, prende=(1, .42, .16, .075, .050), vento=.6, peso=.9, ponta=(pes, .74), bate=("tronco",), folga=.010); fios("juba_b", TU[1], pes, osso=ES, linhas=5, prende=(1, .42, .16, .075, .050), vento=.6, peso=.9, ponta=(pen, .45), bate=("tronco",), folga=.012)
for l in "lr":      # polainas de penugem nas canelas, viradas para baixo
    a, b = h("calf_" + l), t("calf_" + l); d = un(b - a); e1 = un(np.cross(d, X_)); e2 = np.cross(d, e1); c = a + (b - a) * .70; TT = []
    for i in range(16): f = 2 * math.pi * i / 16; o_ = e1 * math.cos(f) + e2 * math.sin(f); k = rg.uniform(.8, 1.2); TT.append(tubo(cubica(c + o_ * .036 - d * .010, c + o_ * .070, c + o_ * .074 + d * .045 * k, c + o_ * .058 + d * .100 * k, 6), [.012, .017, .013, .002], 5, .7))
    peca("polaina" + l, TT, pen, "calf_" + l, True)
# ---------------------------------------------------------------- saia de seda: cinco pétalas com o desenho das asas (borda índigo, faixas e o olho)
coxas = lambda p: (lambda k, x: {PE: 1 - k, "thigh_l": k * x, "thigh_r": k * (1 - x)})(.40 * float(suave(.86, .48, p[2])), float(suave(-.10, .10, p[0]))); NL, NC = 11, 7
for i, (nome, g0, larg, comp) in enumerate((("pet_r", 172, 36, .50), ("pet_l", 8, 36, .50), ("pet_fr", -122, 27, .44), ("pet_fl", -58, 27, .44), ("pet_t", 90, 48, .62))):
    G = [[elipse(g0 + larg * x, .975 - comp * q, .158 + .010 * (i > 1) + .100 * q, .134 + .010 * (i > 1) + .120 * q, -.022) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]; pano(nome, G, PE, coxas, [1, .55, .16, .05, .012] + [0] * (NL - 5), folga=.024 + .008 * (i > 1), vento=1.0, bate=("tronco", "pernas"), peso=.95, dobra=.10, dentro=.25); us = np.linspace(0, NC - 1, 73); x = us / (NC - 1) * 2 - 1; f = 1 - .52 * np.abs(x) ** 1.8 - .030 * np.abs(np.sin(us * 5.5))
    def cor(u, q, f=f, us=us, larg=larg, comp=comp):
        k = float(I(u, us, f)); t_ = q / (NL - 1) / k; w = larg * .0052 * 2; X, Y = (u / (NC - 1) - .5) * w, (q / (NL - 1) - .66) * comp; r_ = math.hypot(X, Y * .9); b = min(u, NC - 1 - u) / (NC - 1) * w
        if r_ < .018: return 5
        if r_ < .031: return 2
        if r_ < .045: return 4
        if t_ > .93 or b < .010: return 4
        if t_ > .84: return 3 if (u * 3.1) % 1 < .62 else 4
        if t_ > .60: return 3
        if t_ > .44: return 2 if (u * 2.3 + .2) % 1 < .70 or t_ > .50 else 0
        return 0
    veste(nome, nome, np.tile(us, (60, 1)), np.linspace(0, 1, 60)[:, None] * f * (NL - 1), .009, [sed, fob, ros, cre, sed, esc], 0, 1, 0, pinta_=cor)
CI = {PE: .8, S1: .2}; peca("cinto", fora_de(lisa(cinta(.962, .996, .012), 3, True), V(0, -.03, .98), .010), pra, CI, True); p, l_, c_, o = base_local(-90, .978, .026); peca("fecho", tubo([p + (l_ * math.cos(a) + c_ * math.sin(a)) * .030 for a in np.linspace(math.radians(130), math.radians(410), 15)], [.002, .009, .012, .009, .002], 6), luz, CI, True)
# ---------------------------------------------------------------- garras curtas nos dedos: a mão lê melhor e o golpe ganha ponta
for l in "lr":
    for f in ("index", "middle", "ring", "pinky"):
        b = f + "_03_" + l
        if b in M.arm.data.bones: a, c = h(b), t(b); d = un(c - a); peca("garra_%s_%s" % (f, l), tubo([c - d * .006, c + d * .008, c + d * .024], [.0070, .0058, .0008], 6), gar, b, True)
M.cfg.update({"raios": {"quadril": (.128, .126), "barriga": (.114, .120), "peito": (.140, .110), "thigh_": (.102, .078), "calf_": (.078, .068), "foot_": (.062, .052), "upperarm_": (.062, .056), "lowerarm_": (.056, .050)}, "vento": {"idle": [0, 1.0, .1], "victory": [0, 1.7, .4], "intro": [0, 1.7, .4]}}); salva(sai)
