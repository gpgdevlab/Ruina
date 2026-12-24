"""SOLENNAR, o Rei Sem Coroa (chefe, 27% maior que os outros). Fica o que é dele e já era bom: corpo de obsidiana com o violeta do Cristal-Mãe por dentro,
coroa de estilhaços flutuando, máscara de pedra-lua e gola de lâminas. Muda: o manto duro virou tecido pesado, rasgado, com o violeta subindo pela barra e o
fio de ouro na beirada; trapos no quadril com física; ombreiras de estilhaço; garras de vidro nos dedos; olho em fenda na máscara.
uso: python solennar.py <solennar.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita, no
ent, sai = sys.argv[1:3]; abre(ent, "solennar"); D["Body"].name = "Corpo"; tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Corpo", "Coroa", "Gola", "Mascara")])
D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons)); irmas.CR = CR = V(0, -.040, 1.690); rg = np.random.default_rng(17); C.corpo = bvh("Corpo"); C.tr = so_tronco("Corpo")
for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = 1.06
for m in list(bpy.data.materials): m.name = m.name if m.name in ("solennar_obsidiana", "solennar_cristal", "solennar_mascara") else "antigo_" + m.name      # manto e ouro novos sem a textura velha
man = mat("manto", (.10, .11, .17)); D["Gola"].data.materials.clear(); D["Gola"].data.materials.append(man); D["Gola"].data.polygons.foreach_set("material_index", [0] * len(D["Gola"].data.polygons))
fob = mat("forro", (.10, .04, .20)); luz = mat("luz", (.62, .30, 1.), 3.2); our = mat("ouro", (.62, .42, .16)); gar = mat("garra", (.05, .045, .10)); cri = mat("lasca", (.40, .20, .78)); esc = mat("escuro", (.02, .015, .035))
PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"; PT = pele_de("Corpo", mistura=({ES: 1.}, .35)); CI = {PE: .70, S1: .30}
# ---------------------------------------------------------------- olho: fenda violeta na máscara de pedra-lua, com a sombra em volta
R = C.R = Rosto("Mascara", "Corpo", eixo_y=-.040, z_olho=1.700, tapa=0.); w_ = lambda u: math.sin(math.pi * min(1, max(0, .05 + .92 * u))) ** .7
for nome, t0, t1, k, e, m in (("orbita_", 11, 50, .0135, .0022, esc), ("olho_", 16, 45, .0062, .0040, luz)): R.remendo(nome, t0, t1, lambda u, k=k: .004 + .014 * u + k * w_(u), lambda u, k=k: .004 + .014 * u - k * w_(u) * .8, e, m)
# ---------------------------------------------------------------- garras: ponta de vidro vulcânico em cada dedo
for l in "lr":
    G = []
    for f in ("thumb", "index", "middle", "ring", "pinky"): a, b = h(f + "_03_" + l), t(f + "_03_" + l); d = un(b - a); L = np.linalg.norm(b - a); q = un(h("hand_" + l) - h("middle_01_" + l)); G.append(tubo([a + d * L * .35, b, b + d * L * .75 + q * L * .10, b + d * L * 1.35 + q * L * .34], [.0085, .0092, .0062, .0008], 6))
    peca("garra_" + l, G, gar, [f + "_03_" + l for f in ("thumb", "index", "middle", "ring", "pinky")])
# ---------------------------------------------------------------- ombreiras: leque de estilhaços que aponta para trás, com o miolo aceso
def lasca(p, d, c, w, esp, ref):
    """lâmina de cristal quebrado: losango que afina até a ponta"""
    a = un(np.cross(d, ref)); b = np.cross(d, a); S_ = ((-.15, .55), (.18, 1.), (.62, .62), (1., .03)); P = [p + d * c * s + a * x * w * k + b * y * esp * k for s, k in S_ for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    return np.array(P), [(4 * j + i, 4 * j + (i + 1) % 4, 4 * j + 4 + (i + 1) % 4, 4 * j + 4 + i) for j in range(3) for i in range(4)] + [(3, 2, 1, 0), (12, 13, 14, 15)]
for l, s in (("l", 1), ("r", -1)):
    u = "upperarm_" + l; o_ = h(u) + V(s * .012, .004, .030); P = []
    for i, (gx, gy, gz, c, w) in enumerate(((.95, .10, .35, .150, .030), (.80, .42, .55, .190, .034), (.45, .62, .75, .175, .032), (.98, -.22, .10, .105, .026), (.70, .18, .85, .120, .026))): d = un(V(s * gx, gy, gz)); P.append((*lasca(o_ + d * .030, d, c, w, .012, Y_), i % 2))
    peca("ombreira_" + l, P, [gar, cri], {"clavicle_" + l: .55, u: .45})
# ---------------------------------------------------------------- manto: preso nos ombros por baixo da gola, pesado, com a barra em farrapos
def rasga(us, n, f0, f1, sem):
    g = np.random.default_rng(sem); f = 1 - .02 * np.abs(np.sin(us * 2.7))
    for c, w, k in zip(np.linspace(us[0] + .3, us[-1] - .3, n) + g.uniform(-.2, .2, n), g.uniform(.14, .40, n), g.uniform(f0, f1, n)): f = f - k * np.clip(1 - np.abs(us - c) / w, 0, 1) ** .75
    return f
OMB = lambda p: {ES: .64, "clavicle_l": .36 * float(suave(-.12, .12, p[0])), "clavicle_r": .36 * float(1 - suave(-.12, .12, p[0]))}; coxas = lambda p: (lambda k, x: {PE: 1 - k, "thigh_l": k * x, "thigh_r": k * (1 - x)})(.45 * float(suave(1.00, .58, p[2])), float(suave(-.10, .10, p[0])))
NL, NC = 13, 11; G = [[elipse(g_, 1.530 - .035 * abs(math.cos(math.radians(g_))) - 1.26 * q, I(q, [0, .10, .35, 1], [.170, .215, .235, .340]), I(q, [0, .10, .35, 1], [.105, .135, .175, .330]), -.018) for g_ in np.linspace(4, 176, NC)] for q in np.linspace(0, 1, NL)]
pano("manto", G, ES, OMB, [1, .55, .10, .02, .004, 0, 0, 0, 0, 0, 0, 0, 0], folga=.026, vento=.75, bate=("tronco", "pernas", "bracos"), peso=2.1, dobra=.09, dentro=.20, inercia=.18)
us = np.linspace(0, NC - 1, 111); fi = rasga(us, 13, .10, .34, 5); fim = lambda u: float(I(u, us, fi)) * (NL - 1); RA = [(rg.uniform(.4, NC - 1.4), rg.uniform(2.2, 5.5), rg.uniform(.5, 1.3), rg.uniform(0, 6)) for _ in range(8)]      # raios violeta que sobem da barra
def cor_m(u, q):
    f = fim(u)
    if u < .20 or u > NC - 1.20: return 2      # o fio de ouro, só nas beiradas da frente
    if q > f - .30: return 1
    return 1 if any(q > f - c and abs(u - (a + .22 * math.sin(q * 2.1 + s) + .10 * math.sin(q * 5.3 + s))) < .055 * (1 - (f - q) / c) ** .6 + .012 for a, c, _, s in RA) else 0
veste("manto", "manto", np.tile(us, (104, 1)), np.linspace(0, 1, 104)[:, None] * fi * (NL - 1), .013, [man, luz, our, fob], 0, 3, 0, pinta_=cor_m)
# ---------------------------------------------------------------- trapos do quadril: um na frente, dois do lado da câmera e dois do outro, em tamanhos diferentes
RX, RY = .150, .128
for i, (nome, g0, larg, comp, sem) in enumerate((("trapo_f", -90, 17, .66, 31), ("trapo_r1", -142, 17, .50, 32), ("trapo_r2", 176, 19, .60, 33), ("trapo_l1", -38, 17, .54, 34), ("trapo_l2", 4, 19, .58, 35))):
    NL2, NC2 = 9, 4; G = [[elipse(g0 + larg * x * (1 - .12 * q), 1.035 - comp * q, RX + .010 + .060 * q, RY + .010 + .070 * q, -.022) for x in np.linspace(-1, 1, NC2)] for q in np.linspace(0, 1, NL2)]
    pano(nome, G, PE, coxas, [1, .50, .14, .04, .010, 0, 0, 0, 0], folga=.020 + .004 * (i % 2), vento=.65, bate=("tronco", "pernas"), peso=1.7, dobra=.10, dentro=.22, inercia=.20); u2 = np.linspace(0, NC2 - 1, 37); f2 = rasga(u2, 4, .14, .42, sem); f3 = lambda u, f2=f2: float(I(u, u2, f2)) * (NL2 - 1)
    veste(nome, nome, np.tile(u2, (54, 1)), np.linspace(0, 1, 54)[:, None] * f2 * (NL2 - 1), .011, [man, luz, fob], 0, 2, 0, pinta_=lambda u, q, f3=f3, i=i: 1 if q > f3(u) - .26 or (q > f3(u) - 2.6 and abs(u - 1.5 - .3 * math.sin(q * 1.9 + i)) < .05) else 0)
# ---------------------------------------------------------------- o fio de ouro velho: aro fino na cintura e o broche rachado que segura o manto
C.tr = so_tronco("Corpo"); G = lisa([[tronco(g_, z + .010 * math.cos(math.radians(g_ + 90)), .014, cy=-.022) for g_ in np.linspace(-180, 180, 41)] for z in (1.052, 1.040, 1.026)], 2, True); peca("aro_c", fora_de(G, V(0, -.022, 1.04), .009), our, CI, True)
for s in (1, -1):
    c = V(s * .155, -.085, 1.478); q, n_, *_ = C.corpo.find_nearest(Vector(c)); q, n_ = np.array(q), np.array(n_); peca("broche%d" % s, [(*torno(q, n_, [(-.004, .024), (.008, .024), (.013, .017)], 6), 0), (*torno(q, n_, [(.006, .013), (.017, .010), (.021, .002)], 6), 1)], [our, luz], {ES: .5, "clavicle_" + ("l" if s > 0 else "r"): .5})
M.cfg.update({"solta_da_mao": ["manto"], "mao_encosta_em": ["crouch", "getup"], "braco_solto_em": {"manto": ["dash_fwd", "crouch_kick", "block", "knockdown", "getup"]}, "vento": {"idle": [0, 1.0, .1], "victory": [0, 1.8, .5], "intro": [0, 1.8, .5], "special": [0, 1.6, .8]}}); salva(sai)
