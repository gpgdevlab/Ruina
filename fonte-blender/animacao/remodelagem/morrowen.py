"""MORROWEN, o guardião da casca. Ficam o corpo de casca rachada com seiva acesa, a galhada, os cipós e os pés de raiz.
Muda: rosto de máscara de madeira com olhos em fenda e barba de raízes; manto e saiote de folhas com física; musgo pendurado nos ombros;
mãos do tamanho certo e o antebraço direito virando tronco com espinhos; cogumelos de prateleira para dar cor.
uso: python morrowen.py <morrowen.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import irmas
from gigantes import *
import bmesh
ent, sai = sys.argv[1:3]; ESC = 1.48; abre(ent, "morrowen"); D["Morrowen_Corpo"].name = "Corpo"; D["Morrowen_Adornos"].name = "adornos"; irmas.CR = CR = V(0, -.065, 1.775); PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"
def tira_ilhas(nome, cond):
    """apaga as peças soltas de uma malha escolhidas por cond(pontos), sem perder a textura das outras"""
    me = D[nome].data; b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); visto = set(); fora = []
    for v in b.verts:
        if v.index in visto: continue
        pilha, ilha = [v], []; visto.add(v.index)
        while pilha:
            x = pilha.pop(); ilha.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in visto: visto.add(y.index); pilha.append(y)
        if cond(np.array([x.co for x in ilha])): fora += ilha
    bmesh.ops.delete(b, geom=fora, context="VERTS"); b.to_mesh(me); b.free(); me.update()
tira_ilhas("adornos", lambda P: (P[:, 2].min() > .70 and P[:, 2].max() < 1.14 and np.abs(P[:, 0]).max() < .33) or (1.72 < P[:, 2].min() and P[:, 2].max() < 1.76 and P[:, 1].max() < -.12))      # saiote duro, cordas e olhos antigos
D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons)); apoia()
for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = ESC
len_ = mat("lenho", (.20, .13, .09)); rai = mat("raiz", (.40, .28, .18)); mus = mat("musgo", (.12, .22, .07)); mup = mat("musgo_p", (.40, .58, .20)); fol = mat("folha", (.10, .24, .08)); fo2 = mat("folha_c", (.32, .46, .15)); fo3 = mat("folha_s", (.66, .40, .12)); fob = mat("forro", (.05, .10, .05)); sei = mat("seiva", (.62, 1., .30), 4.); esc = mat("escuro", (.03, .025, .02)); cog = mat("cogumelo", (.86, .42, .18)); cgb = mat("cogumelo_b", (.90, .80, .62)); cip = mat("cipo", (.44, .36, .20))
rg = np.random.default_rng(44); PT = pele_de("Corpo", mistura=({ES: 1.}, .3)); CRN = CRANIO; R = C.R
# ---------------------------------------------------------------- rosto: máscara de casca, sobrancelha pesada, olho em fenda e barba de raiz
fenda_olho((sei, esc), .002, (8, 52), .0165, .016); R2 = lambda a, z, e: R.cola(a, z, e)
peca("sobrancelha", [tubo([R2(s * a, 1.764 + .020 * (a / 60) ** 1.2 + .003 * math.sin(a * .4 + k), .006 + .004 * k) for a in np.linspace(3, 64 - 6 * k, 9)], [.013, .017, .016, .012, .005], 7) for s in (1, -1) for k in (0,)] + [tubo([R2(s * a, 1.786 + .018 * (a / 60), .003) for a in np.linspace(6, 50, 7)], [.006, .010, .008, .003], 6) for s in (1, -1)], len_, "head", True)
peca("nariz", [tubo([R2(0, z, e) for z, e in ((1.772, .006), (1.745, .010), (1.716, .017), (1.704, .010))], [.010, .010, .015, .008], 7)], len_, "head", True)
for s in (1, -1): peca("maca%d" % s, [tubo([R2(s * a, z, .004) for a, z in ((14, 1.704), (34, 1.708), (56, 1.722), (74, 1.750))], [.007, .015, .014, .004], 7), tubo([R2(s * a, z, .003) for a, z in ((10, 1.678), (32, 1.676), (58, 1.690), (78, 1.716))], [.006, .012, .012, .004], 7)], len_, "head", True)
BR = []
for i, a in enumerate(np.linspace(-78, 78, 15)): p = R2(a, 1.662 + .024 * (abs(a) / 78) ** 2, -.004); o = un((p - CR) * [1, 1, 0]); L = .27 - .13 * (abs(a) / 78) + rg.uniform(-.03, .03); k = rg.uniform(-.025, .025); BR.append((cubica(p, p + o * .034 - Z_ * L * .25, p + o * .036 - Z_ * L * .65 + X_ * k, p + o * .012 - Z_ * L - X_ * k, 11), [.0135, .0150, .0110, .0075, .0025], 6, .9, X_))
fios("barba", BR, rai, linhas=6, prende=(1, .34, .12, .050, .030, .022), vento=.6, peso=1.3, ponta=(mup, .74), bate=("tronco",), folga=.004)
# ---------------------------------------------------------------- musgo nos ombros, com fiapos pendurados, e o manto de folhas nas costas
casca("musgo_o", "Corpo", lambda P, o: (np.isin(o, (ES, "clavicle_l", "clavicle_r", "neck_01")) | (np.isin(o, ("upperarm_l", "upperarm_r")) & (np.abs(P[:, 0]) < .300))) & (P[:, 2] > 1.405 + .050 * (P[:, 1] < -.05)) & (P[:, 2] < 1.62), lambda P: .018 + .010 * np.abs(np.sin(P[:, 0] * 38 + P[:, 1] * 21)), mus, apara=8)
OMB = lambda p: {ES: .70, "clavicle_l": .30 * float(suave(-.12, .12, p[0])), "clavicle_r": .30 * float(1 - suave(-.12, .12, p[0]))}
def folhas(pano_, NL, NC, faixas, pontas, comp, sem):
    """camadas de folha uma por cima da outra, como telha: cada faixa é um pano só, com a barra em pontas e a ponta de cada folha mais clara"""
    g = np.random.default_rng(sem); us = np.linspace(0, NC - 1, pontas * 12 + 1); v = np.linspace(0, 1, 13)
    for k in range(faixas):
        x = us / (NC - 1) * pontas + .5 * (k % 2); n = x.astype(int); r = g.uniform(.72, 1.06, pontas + 2); w = r[n] * (1 - .62 * np.clip(np.abs(x % 1 - .5) * 2, 0, 1) ** 1.8); q0 = k * (1 - comp * .78) / max(1, faixas - 1) if faixas > 1 else 0.; seca = g.random(pontas + 2) < (.10 + .16 * k / faixas)
        def cor(u, q, q0=q0, w=w, seca=seca, k=k): t_ = (q / (NL - 1) - q0) / comp / max(.2, float(I(u, us, w))); m = int(u / (NC - 1) * pontas + .5 * (k % 2)); return (3 if seca[m] else 2) if t_ > .70 else 0
        veste(pano_, "%s_%d" % (pano_, k), np.tile(us, (13, 1)), np.minimum((q0 + v[:, None] * comp * w) * (NL - 1), (NL - 1) * 1.02), .009, [fol, fob, fo2, fo3], 0, 1, 0, desloca=.004 + .011 * (faixas - 1 - k), pinta_=cor)
NL, NC = 12, 11; G = [[elipse(g_, 1.500 - .80 * q, I(q, [0, .16, 1], [.200, .285, .330]), I(q, [0, .16, 1], [.130, .180, .285]), -.015) for g_ in np.linspace(4, 176, NC)] for q in np.linspace(0, 1, NL)]
pano("manto", G, ES, OMB, [1, .9, .10, .012] + [0] * (NL - 4), folga=.032, vento=.60, bate=("tronco", "pernas"), peso=2.4, dobra=.08, dentro=.30, inercia=.16); folhas("manto", NL, NC, 6, 9, .30, 3)
MU = []
for g_, L in ((-172, .26), (-160, .34), (-148, .22), (-136, .30), (-124, .20), (-58, .20), (-46, .28), (-34, .22), (-22, .32), (-8, .26)): a = elipse(g_, 1.452 + .02 * math.sin(g_), .262, .170, -.02); o = un(a * [1, 1, 0]); MU.append((cubica(a, a + o * .030 - Z_ * L * .3, a + o * .034 - Z_ * L * .7, a + o * .020 - Z_ * L, 9), [.017, .022, .018, .011, .002], 6, .5, np.cross(Z_, o)))
fios("musgo_f", MU, mus, osso=ES, linhas=5, prende=(1, .16, .040, .016, .010), vento=.8, peso=1., ponta=(mup, .55), bate=("tronco",), folga=.010)
# ---------------------------------------------------------------- saiote de folhas em quatro panos, preso por um cipó trançado
coxas = lambda p: (lambda k, x: {PE: 1 - k, "thigh_l": k * x, "thigh_r": k * (1 - x)})(.45 * float(suave(.98, .62, p[2])), float(suave(-.10, .10, p[0]))); US = np.linspace(0, 4, 57)
for i, (nome, g0, larg, comp, r0) in enumerate((("saia_r", 180, 50, .40, 0), ("saia_l", 0, 50, .40, 0), ("saia_f", -90, 42, .47, .014), ("saia_t", 90, 48, .45, .014))):
    NL, NC = 8, 5; G = [[elipse(g0 + larg * x * (1 + .06 * q), 1.075 - comp * q, .186 + r0 + .075 * q, .158 + r0 + .085 * q, -.030) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]; pano(nome, G, PE, coxas, [1, .55, .16, .05, .012, 0, 0, 0], folga=.026 + r0, vento=.8, bate=("tronco", "pernas"), peso=1.4, dobra=.10, dentro=.25)
    folhas(nome, NL, NC, 3, 5, .52, 10 + i)
CI = {PE: .85, S1: .15}; peca("cipo", [tubo([elipse(g_, 1.082 + .011 * math.sin(math.radians(g_ * 8 + k * 120)), .190 + .009 * math.cos(math.radians(g_ * 8 + k * 120)), .164 + .009 * math.cos(math.radians(g_ * 8 + k * 120)), -.030) for g_ in np.linspace(-180, 180, 97)], [.0115], 6) for k in range(3)], cip, CI, True)
fios("cipo_p", [(cubica(elipse(g_, 1.075, .205, .185, -.03), elipse(g_, .98, .225, .205, -.03), elipse(g_ + 4, .86, .235, .215, -.03), elipse(g_ - 3, 1.075 - L, .235, .220, -.03), 9), [.010, .009, .008, .013, .004], 6, 1., None) for g_, L in ((-118, .36), (-108, .27))], cip, osso=PE, linhas=6, prende=(1, .10, .02, .006, .004, .003), vento=.5, peso=1.6, cai=6., bate=("pernas",), folga=.030, ponta=(fo2, .72))
# ---------------------------------------------------------------- braço direito de tronco: placas de casca, espinhos e nós nos dedos (é ele que bate mais forte)
for l, k in (("r", 1.), ("l", .55)):
    la, hd = "lowerarm_" + l, "hand_" + l; a0, a1 = h(la), t(la); d = un(a1 - a0); L = np.linalg.norm(a1 - a0)
    for i, g_ in enumerate(np.arange(-180, 180, 40)): b_ = rg.uniform(.7, 1.3); G, c = membro(C.corpo, la, .10 + .09 * rg.random(), .90 + .10 * rg.random(), g_ - 17, g_ + 17, .017 * k * b_, 5, 7, perfil=[.2, 1.1, 1.7, 2.1, 2.0, 1.4, .5]); peca("tronco%d%s" % (i, l), fora_de(lisa(G, 1), c, .016), len_ if i % 3 else rai, la)
    ES_ = []
    for i in range(int(11 * k)): x, g_ = rg.uniform(.30, .85), rg.uniform(-170, 170); p = no(la, x, g_, .066 + .012 * k); o = un(p - a0 - d * ((p - a0) @ d)); ES_.append(tubo([p - o * .020, p + o * .020 - d * .010, p + o * .052 * (.7 + .5 * k) - d * .034], [.014, .010, .001], 5))
    peca("espinho" + l, ES_, len_, la); peca("no_dedo" + l, [bola(h(f + "_01_" + l) + (h(f + "_01_" + l) - h(hd)) * .06 + V(0, 0, .006), (.0125, .0125, .0110), 7, 5) for f in ("index", "middle", "ring", "pinky")], len_, hd, True)
# ---------------------------------------------------------------- cogumelos de prateleira no ombro e na canela, e a brotação nas costas
def cogumelo(p, o, r): o = un(o); u = un(Z_ - o * o[2]); q = p + o * r * .45; return [(*bola(q + u * r * .10, (r, r, r * .46), 11, 7, (un(np.cross(o, u)), o, u)), 0), (*torno(q, u, [(-r * .30, r * .45), (-r * .20, r * .84), (r * .06, r * .92)], 11), 1)]
CG = []
for g_, x, r in ((150, .16, .046), (118, .30, .036), (168, .40, .030)): p = no("upperarm_r", x, g_, .085); a = h("upperarm_r") + (t("upperarm_r") - h("upperarm_r")) * x; CG += cogumelo(p, (p - a) * [1, 1, .3], r)
peca("cogumelo_o", CG, [cog, cgb], "upperarm_r", True); CG = []
for g_, x, r in ((70, .30, .036), (96, .44, .028), (52, .52, .024)): p = no("calf_r", x, g_, .062); a = h("calf_r") + (t("calf_r") - h("calf_r")) * x; CG += cogumelo(p, (p - a) * [1, 1, 0], r)
peca("cogumelo_c", CG, [cog, cgb], "calf_r", True)
M.cfg.update({"raios": {"quadril": (.155, .145), "barriga": (.145, .150), "peito": (.190, .140), "thigh_": (.112, .092), "calf_": (.092, .080), "foot_": (.074, .064), "upperarm_": (.090, .080), "lowerarm_": (.088, .080)}, "vento": {"idle": [0, 1.0, .1], "victory": [0, 1.7, .4], "intro": [0, 1.6, .4]}}); salva(sai)
