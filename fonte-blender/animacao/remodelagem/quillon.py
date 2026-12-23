"""QUILLON, o autômato de corda. Ficam a armadura de porcelana, as juntas, o coração de rubi, as engrenagens do peito e a chave.
Muda: a cabeça vira máscara de boneco de corda, com um pedaço quebrado que mostra as engrenagens e uma lente de rubi; boca de quebra-nozes;
chave maior nas costas; meia capa de hussardo no ombro e abas de fraque, tudo com física; mãos no tamanho certo com nós de latão.
uso: python quillon.py <quillon.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita
ent, sai = sys.argv[1:3]; ESC = 1.36; abre(ent, "quillon"); D["Body"].name = "Corpo"; irmas.CR = CR = V(0, -.060, 1.625); PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"
o = D["Shell"]; rubis = [i for i, m in enumerate(o.data.materials) if "rubi" in m.name]; q = {v for f in o.data.polygons if f.material_index in rubis for v in f.vertices}; P = pts(o); apaga("Shell", np.array([i in q and P[i, 2] > 1.5 for i in range(len(P))]))      # os olhinhos antigos, que sumiam no sprite
P = pts(o); nm, W = matriz_pesos(o); dono = np.array(nm)[W.argmax(1)]
def muda(cond, fn): P[cond] = fn(P[cond])
muda((dono == "head") & (P[:, 2] > 1.768) & (np.abs(P[:, 0]) < .0065), lambda q: V(0, -.03, 1.765) + (q - V(0, -.03, 1.765)) * [2.2, 1.12, 1.18])      # crista de latão um pouco maior
k0 = h("key"); muda(dono == "key", lambda q: k0 + (q - k0) * [2.3, 1.42, 1.42]); o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()
C.corpo = bvh("Corpo", "Shell"); C.tr = so_tronco("Corpo", "Shell"); C.R = R = Rosto("Shell", eixo_y=-.060, z_olho=1.640, tapa=.0); D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons))
for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = ESC
lat = mat("latao", (.72, .46, .14)); eng = mat("engrenagem_n", (.60, .30, .12)); jun = mat("juntas_n", (.05, .055, .08)); rub = mat("rubi_n", (1., .10, .16), 5.); esm = mat("esmalte", (.62, .06, .10)); vel = mat("veludo", (.40, .03, .07)); ves = mat("veludo_s", (.09, .03, .06)); our = mat("galao", (.86, .62, .22)); pel = mat("pele_n", (.80, .74, .66)); esc = mat("escuro", (.03, .02, .03)); por = mat("porcelana_n", (.90, .86, .76))
# ---------------------------------------------------------------- rosto quebrado: um buraco do lado da câmera, engrenagens dentro e a lente no meio
def furo(nome, c, r, e, m, irr=0., n=22, sem=2):
    """mancha irregular colada na cabeça: c = (grau, z), r = (graus, metros)"""
    g = np.random.default_rng(sem); k = 1 + irr * g.uniform(-1, 1, n); G = np.array([[R.cola(c[0] + r[0] * q * k[i % n] * math.cos(2 * math.pi * i / n), c[1] + r[1] * q * k[i % n] * math.sin(2 * math.pi * i / n), e) for i in range(n + 1)] for q in (1, .66, .33, .02)]); peca(nome, fora_de(G, CR, .004), m, "head", True); return G[0]
LZ = 1.648; LG = -38; borda = furo("buraco", (-47, 1.640), (38, .062), .0015, jun, .24)
peca("caco", tubo(borda, [.0052], 5), por, "head"); e_ = lambda a, z, r_, prof=.010: (lambda p, o: [(*torno(p, o, [(-.004, r_ * .80), (-.004, r_), (.004, r_), (.004, r_ * .80)], 12), 0)] + [(*bola(p + (u * math.cos(f) + w * math.sin(f)) * r_ * 1.06, (r_ * .17,) * 3, 5, 4), 0) for u, w in ((un(np.cross(o, Z_)), Z_),) for f in np.arange(8) * math.pi / 4] + [(*bola(p + o * .004, (r_ * .34,) * 3, 7, 5), 1)])(R.cola(a, z, prof), un((R.cola(a, z, .02) - CR) * [1, 1, .3]))
peca("eng_rosto", e_(-72, 1.664, .0190) + e_(-64, 1.618, .0215) + e_(-24, 1.606, .0130), [eng, lat], "head", True)
p = R.cola(LG, LZ, .010); o_ = un((p - CR) * [1, 1, .15]); peca("lente", [(*torno(p, o_, [(-.010, .0275), (.006, .0290), (.013, .0265), (.013, .0205), (.006, .0200)], 16), 0), (*torno(p, o_, [(.002, .0200), (.009, .0165), (.014, .0090), (.0155, .002)], 14), 1)], [lat, rub], "head", True)
R.remendo("palpebra_", 10, 46, lambda u: .0060 + .012 * math.sin(math.pi * u), lambda u: -.0075 + .004 * math.sin(math.pi * u), .0045, esc, lados=(1,)); R.remendo("bochecha_", 30, 48, lambda u: -.028 + .010 * math.sin(math.pi * u), lambda u: -.040 - .010 * math.sin(math.pi * u), .0020, esm, lados=(1,)); peca("sobr_p", tubo([R.cola(a, z, .0035) for a, z in ((10, 1.670), (24, 1.682), (42, 1.680), (54, 1.668))], [.0028, .0042, .0036, .0012], 5, .5), esc, "head")
# boca de quebra-nozes: queixo recortado e bigode pintado de esmalte
for s in (1, -1): peca("risco_q%d" % s, tubo([R.cola(s * a, z, .0012) for a, z in ((17, 1.578), (17, 1.555), (15, 1.530), (12, 1.508))], [.0036], 5, .5), jun, "head"); peca("bigode%d" % s, tubo([R.cola(s * a, z, .005) for a, z in ((0, 1.596), (12, 1.589), (28, 1.590), (40, 1.606), (45, 1.624))], [.0070, .0115, .0090, .0055, .0012], 7, .7), esc, "head", True)
peca("boca", tubo([R.cola(a, 1.577, .0015) for a in np.linspace(-17, 17, 9)], [.0040], 5, .6), jun, "head"); peca("pino_q", [bola(R.cola(s * 74, 1.560, .002), (.013, .013, .013), 9, 6) for s in (1, -1)], lat, "head", True)
peca("aro", [tubo([R.cola(a, 1.716 + .010 * math.cos(math.radians(a)), .003) for a in np.linspace(-180, 180, 41)], [.0075], 6, .8)], lat, "head", True)
# ---------------------------------------------------------------- mãos: nós de latão, para o soco ter peso
for l in "lr": hd = "hand_" + l; peca("nos" + l, [bola(h(f + "_01_" + l) + un(h(f + "_01_" + l) - h(hd)) * .008 + V(0, 0, .008), (.0125, .0125, .0110), 8, 6) for f in ("index", "middle", "ring", "pinky")], lat, hd, True); anel_perna("punho" + l, "lowerarm_" + l, .78, 1.0, .014, lat, bvh("Shell"))
# ---------------------------------------------------------------- meia capa de hussardo: veludo com galões, gola de pelo e cordão, no ombro da câmera
OMB = lambda p: {ES: .62, "clavicle_r": .22 * float(suave(.05, -.10, p[0])) + .02, "upperarm_r": .16 * float(suave(-.14, -.26, p[0]))}
NL, NC = 12, 10; G = [[elipse(g_, 1.452 - .60 * q - .035 * abs(g_ - 176) / 80, I(q, [0, .18, 1], [.190, .345, .385]), I(q, [0, .18, 1], [.105, .165, .235]), -.012) for g_ in np.linspace(96, 238, NC)] for q in np.linspace(0, 1, NL)]
pano("capa", G, ES, OMB, [1, .92, .22, .035, .010] + [0] * (NL - 5), folga=.034, vento=.55, bate=("tronco", "pernas"), peso=2.4, dobra=.12, dentro=.30, inercia=.14); us = np.linspace(0, NC - 1, 100)
def cor_capa(u, q): a, b = u / (NC - 1), q / (NL - 1); return 2 if b > .93 or a < .035 or a > .965 else 1 if .845 < b < .895 or (a > .80 and .10 < b < .74 and (b * 13) % 1 < .34) else 0
veste("capa", "capa", np.tile(us, (70, 1)), np.linspace(0, 1, 70)[:, None] * np.ones(100) * (NL - 1), .014, [vel, our, pel, ves], 0, 3, 2, pinta_=cor_capa)
peca("gola", [bola(elipse(g_, 1.468 + .012 * math.sin(math.radians(g_ * 3)), .182 + .008 * math.sin(g_), .108, -.012), (.030, .030, .026), 8, 6) for g_ in np.linspace(90, 246, 17)], pel, OMB, True)
fita("cordao", [tronco(g_, z, .02) for g_, z in ((-124, 1.440), (-100, 1.395), (-72, 1.385), (-46, 1.410), (-30, 1.450))], .0085, our, B=bvh("Shell"), e=.012, esp=.012, pesos={ES: 1.}, fina=(1, 1, 1, 1))
peca("ombreira_l", [(*torno(h("upperarm_l") + V(.030, 0, .072), V(.35, 0, 1), [(-.008, .066), (.004, .070), (.014, .050), (.018, .010)], 14), 0)], our, "upperarm_l", True)
p = h("upperarm_l") + V(.030, 0, .066); fios("franja", [((lambda b: cubica(b, b + V(math.cos(f), math.sin(f), 0) * .016 - Z_ * .012, b + V(math.cos(f), math.sin(f), 0) * .022 - Z_ * .035, b + V(math.cos(f), math.sin(f), 0) * .020 - Z_ * .062, 5))(p + V(math.cos(f), math.sin(f), -.35 * math.cos(f)) * .064), [.0085, .0085, .0080, .0060], 5, 1., None) for f in np.arange(20) * 2 * math.pi / 20], our, osso="upperarm_l", linhas=3, prende=(1, .30, .12), vento=.3, peso=1.4)
# ---------------------------------------------------------------- abas de fraque: duas atrás, compridas, com forro escuro e botões
coxas = lambda p: (lambda k, x: {PE: 1 - k, "thigh_l": k * x, "thigh_r": k * (1 - x)})(.35 * float(suave(.90, .50, p[2])), float(suave(-.10, .10, p[0]))); NL, NC = 12, 5
for nome, g0 in (("aba_r", 124), ("aba_l", 56)):
    G = [[elipse(g0 + 33 * x * (1 - .38 * q), 1.020 - .66 * q, .205 + .070 * q, .160 + .105 * q, -.022) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]; pano(nome, G, PE, coxas, [1, .60, .18, .05, .012] + [0] * (NL - 5), folga=.046, vento=.85, bate=("tronco", "pernas"), peso=1.35, dobra=.12, dentro=.25); us = np.linspace(0, NC - 1, 49); f = 1 - .10 * np.abs(us / (NC - 1) - .5) * 2
    veste(nome, nome, np.tile(us, (56, 1)), np.linspace(0, 1, 56)[:, None] * f * (NL - 1), .013, [vel, our, ves], 0, 2, 1, pinta_=lambda u, q, NC=NC, NL=NL: int(min(u, NC - 1 - u) < .20 or .90 < q / (NL - 1) < .955))
p, l_, c_, o = base_local(90, 1.005, .020); peca("botoes", [bola(tronco(g_, 1.000, .026), (.014, .014, .014), 9, 6) for g_ in (72, 108)], our, {PE: 1.}, True)
M.cfg.update({"raios": {"quadril": (.165, .155), "barriga": (.140, .145), "peito": (.170, .130), "thigh_": (.120, .096), "calf_": (.096, .084), "foot_": (.074, .064), "upperarm_": (.082, .072), "lowerarm_": (.070, .064)}, "vento": {"idle": [0, .9, .1], "victory": [0, 1.6, .4], "intro": [0, 1.5, .3]}}); salva(sai)
