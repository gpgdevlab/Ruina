"""GRAEL, o sentinela do sino. Fica o que é dele (sino de bronze no lugar da cabeça, ombreiras em escama, trapos cinza, correntes nos braços).
O sino, a fenda, a gola e as ombreiras são os antigos, com o metal pintado por vértice; só entra uma rachadura acesa. Muda: o tabardo, a manta e as correntes com
sininho têm física; as manoplas crescem até o tamanho certo.
uso: python grael.py <grael.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita, no
ent, sai = sys.argv[1:3]; ESC = 1.42; abre(ent, "grael"); D["Grael_Corpo"].name = "Corpo"; FICA = [o.name for o in D if o.type == "MESH" and any(k in o.name for k in ("Metal", "Ombreira", "Gorjal", "Manopla", "Escarpe"))]
tira(*[o.name for o in D if o.type == "MESH" and o.name != "Corpo" and o.name not in FICA]); irmas.CR = CR = V(0, -.057, 1.765)
D["Grael_Metal"].name = "sino"; FICA = [n for n in FICA if n != "Grael_Metal"]
for m in list(bpy.data.materials): m.name = m.name if m.name in ("grael_bronze", "grael_espectro") else "antigo_" + m.name      # o metal antigo fica como era
D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons)); C.corpo = bvh("Corpo"); C.tr = so_tronco("Corpo")
for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = ESC
la_ = mat("la", (.20, .22, .30)); fob = mat("forro", (.06, .07, .11)); bro = mat("latao", (.62, .36, .16)); pat = mat("patina", (.18, .46, .42)); fer = mat("ferro", (.30, .32, .40)); cor = mat("corrente", (.44, .42, .44)); fai = mat("faixa", (.46, .42, .40)); esp = mat("luz", (.60, .90, 1.), 4.); esc = mat("escuro", (.02, .025, .04)); rou = mat("roupa", (.13, .14, .19))
for m in (bro, pat, fer, cor): b_ = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b_.inputs["Metallic"].default_value = .9; b_.inputs["Roughness"].default_value = .38      # peças novas com o mesmo brilho do sino
PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"; PT = pele_de("Corpo", mistura=({ES: 1.}, .3)); BA = pele_de("Corpo", mistura=({S1: .5, PE: .5}, .35))
pinta("Corpo", [rou, fai, fer], lambda c, d: 2 if d[:4] in MAO else 1 if d[:5] in ("calf_", "lower") or d[:5] == "foot_" or d[:5] == "ball_" else 0)
def veste_mats(n, mats, fn):
    """pinta as peças antigas que ficam: fn(centro da face) -> material"""
    me = D[n].data; P = pts(D[n]); me.materials.clear(); [me.materials.append(x) for x in mats]; me.polygons.foreach_set("material_index", [fn(P[list(f.vertices)].mean(0)) for f in me.polygons]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
for n in FICA:
    if "Ombreira" in n or "Gorjal" in n: D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons))
    else: veste_mats(n, [fer], lambda x: 0)
# ---------------------------------------------------------------- o sino antigo, só com uma rachadura por onde a luz vaza
BS = bvh("sino"); R1 = C.R = Rosto("sino", eixo_y=-.057, z_olho=1.735)
def risco(nome, P, w, m, e=.006): return fita(nome, [R1.cola(a, z, .004) for a, z in P], w, m, B=BS, e=e, sub=4, esp=.005, pesos=lambda p: {"head": 1.}, fina=(1, .9, .7, .15))
risco("racha_e", ((-96, 1.572), (-90, 1.610), (-101, 1.650), (-92, 1.690), (-100, 1.735)), .0095, esc, .004); risco("racha", ((-96, 1.574), (-90, 1.610), (-101, 1.650), (-93, 1.686)), .0050, esp, .008); risco("racha_b", ((-101, 1.650), (-112, 1.672), (-118, 1.700)), .0040, esc, .005)
# ---------------------------------------------------------------- manta esfarrapada nos ombros, tabardo comprido na frente e atrás, saiote nos lados
def rasga(us, n, f0, f1, sem):
    g = np.random.default_rng(sem); f = 1 - .03 * np.abs(np.sin(us * 3.1))
    for c, w, k in zip(np.linspace(us[0] + .2, us[-1] - .2, n) + g.uniform(-.15, .15, n), g.uniform(.12, .34, n), g.uniform(f0, f1, n)): f = f - k * np.clip(1 - np.abs(us - c) / w, 0, 1) ** .8
    return f
OMB = lambda p: {ES: .70, "clavicle_l": .30 * float(suave(-.12, .12, p[0])), "clavicle_r": .30 * float(1 - suave(-.12, .12, p[0]))}; coxas = lambda p: (lambda k, x: {PE: 1 - k, "thigh_l": k * x, "thigh_r": k * (1 - x)})(.45 * float(suave(1.02, .60, p[2])), float(suave(-.10, .10, p[0])))
for nome, g0, g1, ry, cp, sem in (("manta_t", 6, 174, .150, .40, 5), ("manta_f", -168, -12, .142, .27, 9)):
    NL, NC = 8, 10; G = [[elipse(g_, 1.468 - cp * q, I(q, [0, .28, 1], [.170, .235, .268]), I(q, [0, .28, 1], [ry - .02, ry + .02, ry + .055]), -.025) for g_ in np.linspace(g0, g1, NC)] for q in np.linspace(0, 1, NL)]
    pano(nome, G, ES, OMB, [1, .75, .16, .04, .01, 0, 0, 0], folga=.030, vento=.9, bate=("tronco",), peso=1.25, dobra=.07, dentro=.25, inercia=.24); us = np.linspace(0, NC - 1, 91); veste(nome, nome, np.tile(us, (46, 1)), np.linspace(0, 1, 46)[:, None] * rasga(us, 11, .18, .46, sem) * (NL - 1), .012, [la_, fob], 0, 1, 0)
US = np.linspace(0, 4, 41); emb = lambda u, q: abs(u - 2) < I(q, [.30, .335, .345, .42, .47, .485, .50], [0, .22, .34, .42, .66, .80, .80]) and .30 < q < .50 or (abs(u - 2) < .13 and .50 < q < .545)      # o sino bordado no tabardo
for i, (nome, g0, larg, comp, r0, sem) in enumerate((("tab_f", -90, 34, .74, .012, 21), ("tab_t", 90, 44, .80, .012, 22), ("tab_r", 180, 34, .56, 0, 23), ("tab_l", 0, 34, .56, 0, 24))):
    NL, NC = 9, 5; G = [[elipse(g0 + larg * x * (1 - .08 * q), 1.120 - comp * q, .158 + r0 + .085 * q, .134 + r0 + .105 * q, -.028) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]
    pano(nome, G, PE, coxas, [1, .55, .16, .05, .012, 0, 0, 0, 0], folga=.026 + r0, vento=.85, bate=("tronco", "pernas"), peso=1.4, dobra=.09, dentro=.25)
    f = rasga(US, 6, .10, .30, sem); veste(nome, nome, np.tile(US, (58, 1)), np.linspace(0, 1, 58)[:, None] * f * (NL - 1), .011, [la_, fob, bro, pat], 0, 1, 0, pinta_=(lambda u, q: 2 if emb(u, q / 8) else 3 if .60 < q / 8 < .635 else 0) if i < 2 else (lambda u, q: 3 if .60 < q / 8 < .635 else 0))
G = lisa([[tronco(g_, z, .012) for g_ in np.linspace(-180, 180, 41)] for z in np.linspace(1.400, 1.090, 14)], 4, True); peca("tunica", fora_de(G, V(0, -.03, 1.25), .012), la_, PT, True)
for i, (a0, a1) in enumerate((((-150, 1.150), (-34, 1.352)), ((-146, 1.352), (-30, 1.180)))): fita("atadura%d" % i, [tronco(a0[0] + (a1[0] - a0[0]) * k, a0[1] + (a1[1] - a0[1]) * k, .03) for k in np.linspace(0, 1, 5)], .018, fai, B=bvh("tunica"), e=.006 + .004 * i, sub=5, esp=.008, pesos=PT, fina=(1, 1, 1))
CI = {PE: .75, S1: .25}; peca("cinto", fora_de(lisa(cinta(1.088, 1.140, .034, cai=lambda g_: .006 * math.cos(math.radians(g_))), 4, True), V(0, -.03, 1.11), .014), fer, CI, True)
peca("cinto_p", [(*caixa(p + o * .010, (l_, o, c_), (.020, .008, .026), .3), i % 2) for i, (p, l_, c_, o) in enumerate(base_local(g_, 1.114, .040) for g_ in np.arange(-174, 180, 24))], [bro, pat], CI, True)
def sininho(c, d, k=1.): return torno(c, d, [(-.030 * k, .006 * k), (-.026 * k, .014 * k), (-.006 * k, .019 * k), (.016 * k, .026 * k), (.026 * k, .036 * k), (.031 * k, .034 * k)], 14)
p, l_, c_, o = base_local(-90, 1.085, .070); peca("sino_b", sininho(p, -Z_, 1.25), bro, CI, True)
# ---------------------------------------------------------------- correntes: enroladas no antebraço e soltas do pulso, com um sininho na ponta
def elos(P, passo=.030, r=.0052, larg=.013):
    """elos de verdade ao longo de uma curva, um de lado e um de frente. Devolve (V, F, u de cada vértice)"""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = lambda x: V(*[I(x, s, P[:, k]) for k in range(3)]); VV, FF, uu = [], [], []
    for i, x in enumerate(np.arange(passo * .6, s[-1] - passo * .3, passo)):
        c = at(x); d = un(at(min(x + .01, s[-1])) - at(max(x - .01, 0))); a = un(np.cross(d, X_ if abs(d[0]) < .8 else Y_)); n_ = a if i % 2 else np.cross(d, a); Q, F = tubo([c + d * math.cos(g) * passo * .74 + n_ * math.sin(g) * larg for g in np.linspace(0, 2 * math.pi, 11)], [r], 5); m = len(VV); VV += list(Q); FF += [tuple(k + m for k in f) for f in F]; uu += [x / s[-1]] * len(Q)
    return np.array(VV), FF, uu
for l, s in (("r", -1), ("l", 1)):
    a_ = "lowerarm_" + l; a0, a1 = h(a_), t(a_); H = [no(a_, k, g_, .047) for k, g_ in zip(np.linspace(.30, .92, 41), np.linspace(0, 360 * 3.2, 41))]; H = [np.array(C.corpo.find_nearest(Vector(p))[0]) + un(p - (a0 + (a1 - a0) * k)) * .010 for p, k in zip(H, np.linspace(.30, .92, 41))]; VE, FE, _ = elos(H, .028, .0055, .013); peca("corrente_" + l, (VE, FE), cor, a_, True)
    p0 = a0 + (a1 - a0) * .90 + V(0, 0, -.036); cu = [p0, p0 + V(s * .004, .004, -.20), p0 + V(s * .004, .006, -.40), p0 + V(0, .006, -.60)]; VC, FC, uc = elos(cu, .030, .0060, .0145); VS, FS = sininho(p0 + V(0, .006, -.630), -Z_, 1.35); n = len(VC); k = len(FC)
    o_ = fios("solta_" + l, [dict(p=cu, V=np.vstack([VC, VS]), F=list(FC) + [tuple(i + n for i in f) for f in FS], u=list(uc) + [1. + float(np.clip((p0[2] - .60 - v[2]) / .60, -.05, .12)) for v in VS])], cor, osso=a_, linhas=9, prende=(1, .002, 0, 0, 0, 0, 0, 0, 0), vento=.25, peso=2.6, cai=9.8, dobra=.02, bate=("tronco", "pernas"), folga=.022); me = o_.data; me.materials.append(bro); me.polygons.foreach_set("material_index", [int(i >= k) for i in range(len(me.polygons))]); me.update()
    peca("aro_" + l, [tubo([a0 + (a1 - a0) * x + (un(np.cross(a1 - a0, Z_)) * math.cos(g) + un(np.cross(np.cross(a1 - a0, Z_), a1 - a0)) * math.sin(g)) * .050 for g in np.linspace(0, 2 * math.pi, 17)], [.010], 7) for x in (.26, .95)], bro, a_, True); ua = "upperarm_" + l
    for i, x in enumerate((.40, .56, .72)): anel_perna("faixa%d%s" % (i, l), ua, x, x + .11, .009 + .003 * (i % 2), fai)
    ca, th = "calf_" + l, "thigh_" + l
    for i, x in enumerate((.10, .24, .38, .52, .66, .80)): anel_perna("faixa_c%d%s" % (i, l), ca, x, x + .10, .008 + .004 * (i % 2), fai)
    placa_membro("joelho" + l, ca, -.09, .13, -64, 64, .016, [pat, bro], esp=.013, perfil=[.5, 1.4, 2.0, 2.0, 1.3, .6], solto={ca: .55, th: .45}); placa_membro("canela" + l, ca, .22, .74, -52, 52, .018, [fer, bro], esp=.010, perfil=[1.2, 1., 1., 1., 1., 1.3])
M.cfg.update({"raios": {"quadril": (.140, .122), "barriga": (.120, .116), "peito": (.158, .128), "thigh_": (.094, .076), "calf_": (.078, .070), "foot_": (.066, .056), "upperarm_": (.076, .066), "lowerarm_": (.074, .068)}, "vento": {"idle": [0, 1.0, .1], "victory": [0, 1.7, .4], "intro": [0, 1.6, .4]}}); salva(sai)
