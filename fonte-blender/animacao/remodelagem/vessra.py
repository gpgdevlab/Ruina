"""VESSRA pela referência do dono do jogo: guerreira do deserto de pele escura, dreads soltos, traje canelado de sobrevivência e um lenço de linho cru
enorme, que dá a volta no ombro e voa atrás com a ponta desfiada. Antes o capuz escondia o rosto e a deixava parecida com a Iskra.
A adaga de osso é dela e ficou, agora com o cabo no meio da palma.
uso: python vessra.py <vessra.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita
ent, sai = sys.argv[1:3]; ESC = 1.26; abre(ent, "vessra"); D["Vessra_Corpo"].name = "Corpo"; D["Vessra_Adaga"].name = "Adaga"; tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Corpo", "Adaga")]); apoio(ESC, {"thigh": 1.05, "upperarm": 1.06, "calf": 1.03}); rg = np.random.default_rng(4)
for m in list(bpy.data.materials): m.name = "antigo_" + m.name      # as texturas antigas ficam para trás
pele = mat("pele", (.20, .11, .08)); cab = mat("cabelo", (.05, .035, .04)); tec = mat("tecido", (.24, .20, .19)); sul = mat("sulco", (.09, .075, .08)); len_ = mat("lenco", (.72, .60, .42)); lsm = mat("lencob", (.52, .41, .28)); cou = mat("couro", (.22, .13, .09)); cob = mat("cobre", (.62, .32, .15)); oss = mat("osso", (.86, .80, .66))
bra = mat("olho", (.95, .95, .97)); iri = mat("iris", (.12, .48, .95)); esc = mat("escuro", (.03, .02, .03)); sbr = mat("sobrancelha", (.04, .03, .04)); boc = mat("boca", (.42, .17, .16))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 0
    if d[:4] in MAO: return 0 if DEDO(d) else 2
    return 1
pinta("Corpo", [pele, tec, cou], cor_corpo); rosto(bra, iri, esc, sbr, None, boc)
PT = pele_de("Corpo", mistura=({"spine_03": 1.}, .1)); BA = pele_de("Corpo", mistura=({"spine_01": .5, "pelvis": .5}, .35))
# ---------------------------------------------------------------- traje canelado: gomos acolchoados com sulco escuro entre eles
def gomos(nome, G, C_, pesos, passo, mats=(tec, sul), corte=.42):
    """G: grade com a ondulação já feita; pinta de escuro as linhas que ficam no fundo do sulco"""
    L = fora_de(G, C_, .008); o = peca(nome, L, list(mats), pesos, True); n = np.asarray(G).shape[1] - 1; k = (np.asarray(G).shape[0] - 1) * n; o.data.polygons.foreach_set("material_index", [int(i < 2 * k and passo((i % k) // n) < corte) for i in range(len(o.data.polygons))]); o.data.update()
onda = lambda x: abs(math.sin(math.pi * x)) ** .55
ZS = np.linspace(1.005, 1.352, 57); GO = 7.; w = lambda j: onda((ZS[::-1][j] - 1.005) / .347 * GO)
G = np.array([[tronco(g_, z + .012 * math.cos(math.radians(g_ + 90)) * (z - 1.0) * 6, .006 + .014 * w(j)) for g_ in np.linspace(-180, 180, 49)] for j, z in enumerate(ZS[::-1])]); gomos("traje", lisa(G, 2, True), V(0, -.03, 1.18), PT, lambda j: (w(j) + w(j + 1)) / 2); C.tr = so_tronco("Corpo"); BT = bvh("Corpo", "traje")
casca("ombros", "Corpo", lambda P, o: (np.isin(o, ("spine_03", "clavicle_l", "clavicle_r", "neck_01")) | (np.char.startswith(o.astype(str), "upperarm") & (np.abs(P[:, 0]) < .19))) & (P[:, 2] > 1.325) & (P[:, 2] < 1.455), .011, tec, apara=10)
for l, s in (("l", 1), ("r", -1)):
    for osso, s0, s1, nq, e in (("upperarm_" + l, .20, 1.02, 6, .012), ("thigh_" + l, .12, .84, 6, .015)):
        nv = nq * 8 + 1; f = lambda j: onda(j / (nv - 1) * nq); G, c_ = membro(C.corpo, osso, s0, s1, -180, 180, .010, 25, nv, (s, 0, .4) if osso[0] == "u" else (0, -1, 0), [.4 + e * 100 * f(j) for j in range(nv)]); gomos("gomo_%s" % osso, G, c_, pele_de("Corpo", n=5), lambda j, f=f: (f(j) + f(j + 1)) / 2)
peca("placa_p", fora_de(lisa([[tronco(g_, z, .030 - .006 * abs(g_ + 90) / 26) for g_ in np.linspace(-116, -64, 9)] for z in np.linspace(1.330, 1.075, 9)], 2), V(0, -.03, 1.2), .012), cou, PT, True)
for i, z in enumerate((1.300, 1.235, 1.170, 1.105)): peca("fecho%d" % i, tubo([tronco(g_, z, .038) for g_ in np.linspace(-108, -72, 7)], [.007], 6, .7), cob if i % 2 == 0 else esc, PT, True)
for s in (-1, 1): peca("cano%d" % s, tubo([tronco(-90 + s * a, z, .026) for a, z in ((34, 1.02), (40, 1.10), (43, 1.20), (40, 1.29), (30, 1.37))], [.0095], 7), sul, PT, True)      # mangueira de água do traje
# ---------------------------------------------------------------- cinto, bolsas e cantil
CI = {"pelvis": .75, "spine_01": .25}; peca("cinto", fora_de(lisa(cinta(.968, 1.012, .024), 4, True), V(0, -.03, .99), .014), cou, CI, True); p, l_, c_, o = base_local(-90, .990, .034); peca("fivela", [torno(p, o, [(-.010, .028), (.000, .031), (.008, .024)], 10, l_)], cob, CI, True)
for i, (g_, z, r) in enumerate(((-150, .955, (.034, .022, .036)), (-30, .955, (.032, .021, .034)))): p, l_, c_, o = base_local(g_, z, .026 + r[1]); peca("bolsa%d" % i, [(*caixa(p, (l_, o, c_), r, .3), 0), (*caixa(p + c_ * r[2] * .62 + o * .004, (l_, o, c_), (r[0] * 1.06, r[1] * 1.08, r[2] * .42), .3), 1), (*bola(p + o * r[1] * 1.15 + c_ * r[2] * .25, (.006, .006, .006), 7, 5), 2)], [cou, tec, cob], {"pelvis": 1.}, True)
# ---------------------------------------------------------------- dreads: rasteiros até a nuca e soltos dali para baixo, com anéis de cobre
irmas.CR = CR; touca(cab, .009); azs = np.linspace(-108, 108, 25); penteado(cab, (180, 24), azs, (.0095, .0135, .0135, .011), .012, alto=.006, chato=.85); H, AN = [], []
for i, (az, el, c) in enumerate([(az, el, c) for el, c, az_ in ((26, .30, (150, 168, 186, 204, 222)), (4, .31, (118, 134, 150, 166, 182, 198, 214, 230, 242)), (-18, .27, (140, 158, 176, 194, 212, 226))) for az, c in [(a, c * rg.uniform(.86, 1.08)) for a in az_]] + [(-88, 8, .235), (-74, 14, .20), (88, 8, .235), (74, 14, .20), (-100, 2, .27), (100, 2, .27)]):
    p, d = cranio(az, el, .010); lado = V(d[0], max(d[1], .15) if abs((az + 180) % 360 - 180) > 95 else d[1] * .3, 0); q = p + d * .030 + V(0, .010, -.020); r = rg.uniform(.0095, .0120); H.append((cubica(p - d * .006, q + d * .012, q + lado * .045 + V(0, 0, -c * .5), q + lado * .030 + V(0, .010, -c), 12), [r * .9, r, r * 1.05, r * .95, r, r * .8, r * .45], 6, .95, None))
fios("dreads", H, cab, linhas=6, prende=(1, .34, .10, .035, .018, .012), bola_=CRANIO, vento=.50, peso=1.35)
AN = [dict(p=H[i][0], V=np.vstack([torno(H[i][0][int(round(k * 11))], un(H[i][0][min(11, int(round(k * 11)) + 1)] - H[i][0][int(round(k * 11)) - 1]), [(-.010, .013), (-.007, .0165), (.007, .0165), (.010, .013)], 8)[0]]), F=torno(V(0, 0, 0), Z_, [(-.010, .013), (-.007, .0165), (.007, .0165), (.010, .013)], 8)[1], u=[k] * 32) for i, k in ((1, .62), (4, .45), (6, .70), (9, .50), (11, .62), (15, .55), (20, .55), (22, .5), (24, .72))]
fios("aneis", AN, cob, linhas=6, prende=(1, .34, .10, .035, .018, .012), bola_=CRANIO, vento=.50, peso=1.35)
peca("testeira", fora_de(lisa([[cranio(az, I(abs(az), [0, 30, 60, 90], [31, 32, 24, 8]) + k, .010)[0] for az in range(-100, 101, 8)] for k in (4, -4)], 3), CR, .007), cou, "head", True); p, d = cranio(0, 31, .017); peca("pingo", bola(p, (.013, .007, .015), 8, 6), cob, "head", True)
# ---------------------------------------------------------------- lenço de linho: voltas grossas no pescoço, uma faixa que atravessa o peito e as pontas que voam
OM = lambda g_, q, k: (lambda f: V(math.cos(f) * I(q, [0, .4, 1], [.080, .150, .205]), -.024 + math.sin(f) * I(q, [0, .4, 1], [.080, .108, .140]), I(q, [0, .4, 1], [1.492, 1.452, 1.350]) + .016 * math.sin(2 * f + 1 + k) * q - .030 * max(0, -math.sin(f + .5)) * q))(math.radians(g_))
GM = np.array([[OM(g_, q, 0) for g_ in np.linspace(-180, 180, 73)] for q in np.linspace(0, 1, 33)]); BC = bvh("Corpo", "ombros", "traje", "placa_p")
for j in range(33):
    for i in range(73):
        p = GM[j, i]; c = V(p[0] * .55, -.02, p[2] - .03); d = un(p - c); x = BC.ray_cast(Vector(c + d * .3), Vector(-d)); r = (np.array(x[0]) - c) @ d + .012 if x[0] else 0; f = math.radians(i * 5); GM[j, i] = c + d * (max(r, (p - c) @ d) + .017 * abs(math.sin(j / 32 * math.pi * 3.5 + .9 * math.sin(f + .6) + .5 * math.sin(2 * f))) ** .7)      # pregas que dão a volta torta no ombro
peca("volta", fora_de(lisa(GM, 1, True), V(0, -.02, 1.38), .012), len_, pele_de("Corpo", n=16, mistura=({"spine_03": 1.}, .4)), True)
peca("gola", [tubo([V(math.cos(a) * (.077 + .010 * j), -.046 + math.sin(a) * (.078 + .012 * j), 1.520 - .024 * j + .010 * math.sin(2 * a + j * 2.2) + .012 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 29)], [.017, .021, .016, .022, .017], 8, .70, Z_) for j in range(2)], len_, {"neck_01": .55, "spine_03": .45}, True); BX = bvh("traje", "placa_p", "ombros", "Corpo", "cinto")
for j in range(4): fita("faixa%d" % j, [tronco(g_, z - .030 * j, .03) for g_, z in ((-36, 1.375), (-58, 1.300), (-84, 1.215), (-112, 1.130), (-140, 1.060), (-166, 1.020))], .021, len_ if j % 2 == 0 else lsm, B=BX, e=.012 + .004 * (j % 2), esp=.010, pesos=PT, fina=(1, 1, 1, .9))
OMB = lambda p: {"spine_03": .74, "clavicle_l": .26 * float(suave(-.12, .12, p[0])), "clavicle_r": .26 * float(1 - suave(-.12, .12, p[0]))}
def rasga(us, n, fundo, sem):
    g = np.random.default_rng(sem); f = 1 - .02 * np.abs(np.sin(us * 3.1))
    for c, w, k in zip(np.linspace(us[0] + .3, us[-1] - .3, n) + g.uniform(-.2, .2, n), g.uniform(.10, .30, n), g.uniform(.04, fundo, n)): f = f - k * np.clip(1 - np.abs(us - c) / w, 0, 1)
    return f
NL, NC = 14, 10; G = [[elipse(g_ - 8 * q, 1.410 - 1.03 * q, I(q, [0, .2, 1], [.178, .215, .27]) * (1 + .06 * q * math.sin(math.radians(g_) * 9)), I(q, [0, .2, 1], [.125, .155, .27]) * (1 + .08 * q * math.sin(math.radians(g_) * 9)), -.012) for g_ in np.linspace(58, 172, NC)] for q in np.linspace(0, 1, NL)]
pano("manto", G, "spine_03", OMB, [1, .9, .10, .012] + [0] * (NL - 4), folga=.030, vento=1.35, bate=("tronco", "pernas", "bracos"), peso=.85, dobra=.09, dentro=.30, inercia=.36); us = np.linspace(0, NC - 1, 97)
veste("manto", "manto", np.tile(us, (72, 1)), np.linspace(0, 1, 72)[:, None] * (rasga(us, 13, .17, 5) * (1 - .20 * (1 - us / (NC - 1)))) * (NL - 1), .010, [len_, lsm], 0, 1, 0, pinta_=lambda u, q: int(.86 < q / (NL - 1) < .89 or .915 < q / (NL - 1) < .935))      # duas listras tecidas perto da barra
NL, NC = 11, 4; A0 = tronco(-32, 1.372, .055); G = [[A0 + V(.040 * (u - .5) * 2 * (1 + .5 * q), .004 - .012 * abs(u - .5) + .05 * q, -.46 * q) for u in np.linspace(0, 1, NC)] for q in np.linspace(0, 1, NL)]      # termina acima do quadril: comprida, ela passava entre as pernas e, nos golpes, voava reta para a frente
pano("ponta", G, "spine_03", OMB, [1, .50, .10, .02] + [0] * (NL - 4), folga=.044, vento=.55, bate=("tronco", "pernas", "bracos"), peso=1.7, dobra=.10, dentro=.28, inercia=.14); us = np.linspace(0, NC - 1, 25); veste("ponta", "ponta", np.tile(us, (48, 1)), np.linspace(0, 1, 48)[:, None] * rasga(us, 4, .14, 9) * (NL - 1), .010, [len_, lsm], 0, 1, 0, pinta_=lambda u, q: int(.84 < q / (NL - 1) < .88))
# ---------------------------------------------------------------- braçadeira, joelheira e bota de cano enfaixado
for l, s in (("l", 1), ("r", -1)):
    a_, ca, th = "lowerarm_" + l, "calf_" + l, "thigh_" + l; G, c_ = membro(C.corpo, a_, .20, .93, -180, 180, .014, 25, 6, perfil=[.8, 1.1, 1.15, 1.1, 1., .8]); peca("bracal" + l, fora_de(G, c_, .010), cou, pele_de("Corpo", mistura=({a_: 1.}, .7)), True); BB = bvh("bracal" + l)
    for i, x in enumerate((.20, .52, .84)): anel_perna("aro%d%s" % (i, l), a_, x, x + .07, .006, cob if i != 1 else sul, BB)
    placa_membro("cotovelo" + l, a_, -.08, .14, -70, 70, .014, [tec, sul], frente=(0, 1, 0), esp=.010, perfil=[.5, 1.1, 1.4, 1.4, 1.1, .6], solto={a_: .5, "upperarm_" + l: .5})
    casca("bota" + l, "Corpo", lambda P, o, l=l: np.isin(o, ["foot_" + l, "ball_" + l]) | ((o == ca) & (P[:, 2] < .330)), .010, cou, apara=12)
bota(cou, esc, cob, .34); BT = bvh("Corpo", "botal", "botar")
for l in "lr":
    ca, th = "calf_" + l, "thigh_" + l
    for i, x in enumerate((.36, .47, .58, .69, .80)): anel_perna("faixa_b%d%s" % (i, l), ca, x, x + .070, .009 + .002 * (i % 2), lsm if i % 2 == 0 else len_, BT)
    placa_membro("joelho" + l, ca, -.12, .20, -70, 70, .012, [cou, cob], esp=.012, perfil=[.5, 1.2, 1.7, 1.7, 1.2, .6], solto={ca: .55, th: .45}); anel_perna("correia" + l, th, .84, .90, .020, cou)
G, c_ = membro(C.corpo, "thigh_r", .30, .56, 62, 118, .030, 9, 5); peca("coldre", fora_de(G, c_, .026), cou, "thigh_r", True)      # bolsa da coxa, do lado da câmera
for i, x in enumerate((.32, .52)): anel_perna("tira_c%d" % i, "thigh_r", x, x + .035, .030, sul)
# ---------------------------------------------------------------- adaga de osso: o cabo atravessa a palma e a lâmina é que corta
pega("l", ESC, (30, 78, 120)); pc, la, fr, pa = pega("r", ESC, (52, 135, 200)); o = D["Adaga"]; o.data.materials[0], o.data.materials[1] = oss, cou; P = pts(o); cabo = np.unique([v for f in o.data.polygons if f.material_index == 1 for v in f.vertices]); cb = P[cabo].mean(0); ex = np.linalg.svd(P - P.mean(0), full_matrices=False)[2][0]; ex = ex * (1 if (P.mean(0) - cb) @ ex > 0 else -1); alvo = la if ex @ la > 0 else -la
osso_arma(pc, "hand_r", "i_adaga"); P = (P - cb) @ gira(ex, un(alvo + fr * .18)).T * 1.12 + pc + solta("i_adaga", "r"); o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update(); o.vertex_groups.clear(); g = o.vertex_groups.new(name="i_adaga"); g.add(list(range(len(P))), 1., "REPLACE"); k = (P - pc - solta("i_adaga", "r")) @ un(alvo + fr * .18); osso_arma(pc + un(alvo + fr * .18) * k.max() * .72 + solta("i_adaga", "r"), "i_adaga"); print("lamina", round(float(k.max()), 3), "cabo", round(float(k.min()), 3))
for ac, gr in (("jab", (0, 0, 30, 46, 46, 30, 10, 0)), ("crouch_punch", (0, 0, 30, 46, 46, 30, 10, 0)), ("jump_punch", (0, 0, 14, 34, 46, 46, 46, 34, 14, 0))): torce_em("hand_r", np.cross(la, fr), ac, gr)      # o pulso deita e a lâmina vai na frente
M.cfg.update({"raios": {"quadril": (.135, .135), "barriga": (.125, .130), "peito": (.140, .112), "thigh_": (.112, .088), "calf_": (.080, .070), "foot_": (.064, .054), "upperarm_": (.070, .062), "lowerarm_": (.064, .056)}, "vento": {"intro": [0, 1.9, .5], "victory": [0, 1.9, .5], "idle": [0, .9, .1]}}); perfil(.013); salva(sai)
