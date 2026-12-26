"""O VIGIA OCO, chefe da Ruína. Capuz e casaca dos Sem-Nome, capa e saia de folhas em branco costuradas, e ninguém dentro: na abertura da frente e no capuz só há o vazio estrelado da janela do Arquivo.
As luvas e as botas ficam soltas, porque não existe braço nem perna. Atrás do capuz, o anel que não fecha.
Corpo do Thor, bem mais fino e 14% maior. uso: python vigia.py <thor.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; TAM = 1.14; ESC = 1.12; abre(ent, "vigia"); rg = np.random.default_rng(3)
FICA = ("Corpo", "cabeca", "botal", "botar"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in FICA], exceto=FICA)
OMBRO = .034      # o mesmo corpo emprestado do Zahrak: ombro mais perto do centro e tudo mais fino
BRACO = ("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")
bpy.context.view_layer.objects.active = M.arm; M.arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
for b in M.arm.data.edit_bones:
    if b.name.split("_")[0] in BRACO: b.use_connect = False
def filhos(b): return [b] + [y for x in b.children for y in filhos(x)]
for l, s_ in (("l", 1), ("r", -1)):
    cl = M.arm.data.edit_bones["clavicle_" + l]; X_o = [(b, b.head.copy(), b.tail.copy()) for b in filhos(cl) if b != cl]
    for b, a_, c_ in X_o: b.head = a_ - Vector((s_ * OMBRO, 0, 0)); b.tail = c_ - Vector((s_ * OMBRO, 0, 0))
bpy.ops.object.mode_set(mode="OBJECT")
o = D["Corpo"]; nm, W = matriz_pesos(o); P = pts(o); dl = np.array([1. if g.endswith(("_l", "_r")) and g.split("_")[0] in BRACO else .5 if g.startswith("clavicle") else 0. for g in nm]); P[:, 0] -= np.sign(P[:, 0]) * OMBRO * (W @ dl); o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()
do_ = np.array(nm)[W.argmax(1)]; alisa("Corpo", lambda P: np.array([1. if x[:5] == "spine" or x[:4] == "clav" or x == "pelvis" else .8 if x[:5] in ("upper", "thigh") else .0 for x in do_]), 26, .5)
alisa("Corpo", lambda P: ((P[:, 1] < -.04) & (P[:, 2] > 1.12) & (P[:, 2] < 1.46) & (np.abs(P[:, 0]) < .16)).astype(float), 60, .5)
for n in ("Corpo", "botal", "botar"): afina(n, {"upperarm": .57, "lowerarm": .66, "spine_03": .74, "spine_02": .78, "spine_01": .80, "pelvis": .70, "thigh": .66, "calf": .72, "clavicle": .74, "foot": .84, "ball": .84})
# tudo 14% maior, osso e malha juntos: daqui em diante as medidas já são as do tamanho final
bpy.context.view_layer.objects.active = M.arm; bpy.ops.object.mode_set(mode="EDIT")
X_o = [(b, b.head * TAM, b.tail * TAM) for b in M.arm.data.edit_bones]
for b, a_, c_ in X_o: b.use_connect = False
for b, a_, c_ in X_o: b.head = a_; b.tail = c_
bpy.ops.object.mode_set(mode="OBJECT")
for n in FICA: P = pts(n) * TAM; D[n].data.vertices.foreach_set("co", P.astype(np.float32).ravel()); D[n].data.update()
Z = lambda z: z * TAM
pap = mat("papel", (.84, .78, .72)); pap2 = mat("papel_e", (.55, .48, .54)); man = mat("manto", (.32, .31, .50)); man2 = mat("manto_e", (.17, .16, .30)); cos_ = mat("costura", (.45, .32, .36)); vin = mat("vinho", (.42, .16, .20)); vin2 = mat("vinho_e", (.22, .09, .15)); our = mat("ouro", (.80, .60, .28)); our2 = mat("ouro_e", (.44, .30, .18))
vaz = mat("vazio", (.13, .06, .28)); esc = mat("escuro", (.02, .01, .05)); luz_ = mat("luz", (.85, .75, 1.), 1.2); luv = mat("luva", (.36, .22, .25)); sol = mat("sola", (.09, .06, .08))
W_ = matriz_pesos(D["Corpo"]); dono = np.array(W_[0])[W_[1].argmax(1)]; C.corpo = BC = bvh("Corpo"); C.tr = so_tronco("Corpo"); PT = pele_de("Corpo"); PC = pts("Corpo")
for n in ("Corpo",): D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons))
# ---------------------------------------------------------------- mangas e luvas: a manga acaba no meio do antebraço e a luva começa quase no punho; no meio não há nada
casca("tunica", "Corpo", lambda P, o: np.isin(o.astype(str), ["spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r"]) & (P[:, 2] > Z(.95)) & ~((np.abs(P[:, 0]) < .070 + .040 * suave(Z(1.10), Z(1.40), P[:, 2])) & (P[:, 1] < -.01)), .015, man, apara=14)
for l in "lr": casca("manga" + l, "Corpo", lambda P, o, l=l: np.isin(o.astype(str), ["upperarm_" + l]) & (np.abs(P[:, 0]) > .165), .014, man, apara=8)
for l in "lr":
    G_, c_ = membro(BC, "lowerarm_" + l, -.06, .56, -180, 180, 1., 25, 7, perfil=[.022, .026, .032, .040, .050, .060, .070]); peca("boca_m" + l, fora_de(G_, c_, .009, 0, 1, 0), [man, esc], "lowerarm_" + l, True)
    peca("barra_m" + l, tubo(G_[-1], [.0095], 6, .8), pap, "lowerarm_" + l, True); peca("fundo_m" + l, [(np.vstack([G_[3] * .8 + c_[3] * .2, c_[3][:1]]), [(i, i + 1, 25) for i in range(24)], 0)], esc, "lowerarm_" + l)
    G_, c_ = membro(BC, "lowerarm_" + l, .76, 1.03, -180, 180, 1., 25, 5, perfil=[.044, .034, .022, .014, .012]); peca("punho" + l, fora_de(G_, c_, .009, 0, 1, 2), [vin, esc, our], "lowerarm_" + l, True); peca("aro_p" + l, tubo(G_[0], [.0080], 6, .9), our, "lowerarm_" + l, True)
    peca("fundo_p" + l, [(np.vstack([G_[1], c_[1][:1]]), [(i, i + 1, 25) for i in range(24)], 0)], esc, "lowerarm_" + l); M.cfg.setdefault("escala", {})["hand_" + l] = ESC
apaga("Corpo", np.isin(dono, ["lowerarm_l", "lowerarm_r", "upperarm_l", "upperarm_r", "neck_01", "head", "thigh_l", "thigh_r", "calf_l", "calf_r"]) | (np.isin(dono, ["foot_l", "foot_r", "ball_l", "ball_r"]) & (PC[:, 2] < Z(.16))))
pinta("Corpo", [vaz, luv], lambda c, d: 1 if d[:4] in MAO else 0); tira("cabeca"); C.tr = so_tronco("Corpo", "tunica")
rg = np.random.default_rng(11); H = []
for z, x in ((1.42, -.10), (1.37, .05), (1.33, -.16), (1.24, -.05), (1.19, -.15), (1.11, .07), (1.12, -.11)): p = tronco(-90 + x * 420, Z(z), .004, b=so_tronco("Corpo")); H.append((*bola(p, (.0085, .0085, .0085), 6, 5), 0))
peca("estrelas", H, luz_, PT)      # o mesmo céu da janela do Arquivo, aceso dentro do peito
# ---------------------------------------------------------------- capuz: arcos da borda até a nuca; dentro, um fundo escuro com duas ou três estrelas e nenhum rosto
CP = V(0, -.035, Z(1.720)); NA = 33; AA = np.radians(np.linspace(-150, 150, NA))
ARC = [(-.225, .112, .186, -.030), (-.200, .136, .206, -.008), (-.145, .146, .214, .004), (-.075, .150, .214, .010), (.005, .148, .200, .006), (.075, .134, .170, -.012), (.125, .108, .130, -.040), (.160, .070, .086, -.074), (.176, .004, .012, -.110)]      # y, meia largura, altura, quanto o topo sobe
G = np.array([[CP + V(w * math.sin(a), y - .030 * max(0, math.cos(a)) * (j < 2), dz + hh * math.cos(a) * (1. if math.cos(a) > 0 else 1.10)) * V(1, 1, 1) + V(.010 * math.sin(3.1 * a + j) * (j > 1), .008 * math.cos(4 * a + 2 * j) * (j > 2), 0) for a in AA] for j, (y, w, hh, dz) in enumerate(ARC)])
PHD = lambda p: (lambda k: {"head": 1 - k, "spine_03": k})(float(suave(Z(1.70), Z(1.56), p[2])) * .8)
peca("capuz", fora_de(G, CP, .012, 0, 1, 0), [man, esc], PHD, True); peca("capuz_b", tubo(G[0], [.012, .015, .017, .015, .012], 8, .9), vin, PHD, True)
peca("capuz_c", [tubo(G[j], [.0060], 5) for j in (1, 5)], man2, PHD, True)
peca("oco", [(*bola(CP + V(0, -.050, .010), (.112, .080, .165), 18, 12), 0)], esc, "head", True); rg = np.random.default_rng(5)
peca("estrelas_c", [(*bola(CP + V(x, -.134 + abs(x) * .20, z), (.0075, .0075, .0075), 6, 5), 0) for x, z in ((-.030, .055), (.026, -.010), (-.012, -.070))], luz_, "head")
# ---------------------------------------------------------------- o anel que não fecha, inclinado para a câmera para ser lido de lado; o pedaço que falta boia em volta do vão
na = un(V(-.86, -.50, 0)); ua = np.cross(Z_, na); CA = CP + V(.175, .150, .050); RA = .262; an = lambda f, r=RA: CA + (ua * math.cos(f) + Z_ * math.sin(f)) * r; s_ = -1 if ua[1] < 0 else 1; F = np.radians(np.linspace(68, 68 + 296, 61)) if s_ > 0 else np.radians(np.linspace(180 - 68, 180 - 68 - 296, 61))
peca("anel", [(*tubo([an(f) for f in F], [.0085, .0165, .0175, .0175, .0165, .0085], 8, .8, na), 0)] + [(*tubo([an(F[i], RA + .002), an(F[i + 1], RA + .002)], [.0205], 8, .85, na), 1) for i in (9, 20, 30, 40, 51)], [our, our2], {"head": .55, "spine_03": .45}, True)
gap = lambda k: F[-1] + (F[-1] - F[-2]) * 60 / 296 * 61 / 60 * 60 * k; peca("cacos", [(*caixa(an(gap(k), RA + d), (un(np.array(an(gap(k) + .02)) - an(gap(k))), na, un(np.array(an(gap(k))) - CA)), (a, .010, b)), 0) for k, d, a, b in ((.22, .012, .020, .013), (.50, .034, .015, .011), (.76, .016, .012, .010))], our, {"head": .55, "spine_03": .45})
# ---------------------------------------------------------------- gola larga de pontas caídas, por cima do manto
def gola(k, a):      # k: 0 no pescoço, 1 na barra. As quatro pontas descem no peito, nas costas e nos ombros
    pt = abs(math.cos(2 * a)) ** 1.6; r = .100 + (.195 + .075 * pt) * k; return V(r * 1.16 * math.cos(a), -.020 + r * .92 * math.sin(a), Z(1.622) - (.030 + .095 * pt) * k ** 1.9)
GO = lambda p: (lambda k: {"spine_03": 1 - k, ("clavicle_l" if p[0] > 0 else "clavicle_r"): k})(float(suave(.10, .30, abs(p[0]))) * .7); AG = np.radians(np.linspace(-62, 242, 65))
G = np.array([[gola(k, a) for a in AG] for k in np.linspace(0, 1, 9)]); peca("gola", fora_de(G, V(0, -.02, Z(1.30)), .013, 0, 1, 0), [vin, vin2], GO, True); peca("gola_b", tubo(G[-1], [.0075], 6, .8), our, GO, True)
a0 = AG[0]; peca("gola_f", [(*tubo([gola(.10, a) + V(0, -.004, 0) for a in np.radians(np.linspace(-118, -62, 9))], [.0125], 7), 0), (*caixa(gola(.10, math.radians(-90)) + V(0, -.014, -.004), (X_, Z_, Y_), (.022, .022, .010)), 0)], our, "spine_03", True)
# ---------------------------------------------------------------- manto das costas e as duas abas da frente: folhas em branco, uma costurada na outra
folhas = lambda NCf, NLf, bar: (lambda u, q: 2 if abs((u * NCf) % 1 - .5) > .455 or abs((q * NLf + .5 * (int(u * NCf) % 2)) % 1 - .5) > .462 else 1 if (int(u * NCf) * 7 + int(q * NLf + .5 * (int(u * NCf) % 2)) * 3) % 5 == 0 else 0)
NL, NC = 11, 9; ZC = Z(1.47); G = [[V((.215 + .075 * q) * math.cos(math.radians(g_)), .000 + (.135 + .165 * q) * math.sin(math.radians(g_)), ZC - .035 * abs(math.cos(math.radians(g_))) - Z(1.27) * q) for g_ in np.linspace(-6, 186, NC)] for q in np.linspace(0, 1, NL)]
pano("manto", G, "spine_03", lambda p: (lambda k: {"spine_03": 1 - k, "pelvis": k})(float(suave(Z(1.25), Z(.90), p[2])) * .6), [1, .60, .10, .03, .010, .004, 0, 0, 0, 0, 0], folga=.026, vento=.8, bate=("tronco", "pernas", "bracos"), peso=1.8, dobra=.12, dentro=.25, inercia=.22, macio=True)
def barra(nc, sem, n=65):      # barra rasgada, folha por folha
    rg = np.random.default_rng(sem); us = np.linspace(0, nc - 1, n); return us, 1 - .02 - np.interp(us, np.linspace(0, nc - 1, 27), rg.uniform(0, .070, 27))
us, fim = barra(NC, 3); fo = folhas(1.15, .92, 0); veste("manto", "manto", np.tile(us, (52, 1)), np.linspace(0, 1, 52)[:, None] * fim * (NL - 1), .010, [pap, pap2, cos_, man2], 0, 3, 2, desloca=.004, pinta_=fo)
def COX(p): k = float(suave(Z(1.0), Z(.62), p[2])) * .70; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
for nome, g0, g1, r0, sem in (("saia_l", -84, 96, 0., 5), ("saia_r", -78, -276, .012, 8)):
    NL2, NC2 = 10, 8; G = [[elipse(g_, Z(1.030) - Z(.86) * q, .140 + r0 + .120 * q, .125 + r0 + .125 * q, -.028) for g_ in np.linspace(g0, g1, NC2)] for q in np.linspace(0, 1, NL2)]
    pano(nome, G, "pelvis", COX, [1, .55, .16, .05, .015, .005, 0, 0, 0, 0], folga=.016 + r0, vento=.6, bate=("tronco", "pernas"), peso=2.0, dobra=.12, dentro=.25, inercia=.18, macio=True); us, fim = barra(NC2, sem, 57)
    veste(nome, nome, np.tile(us, (44, 1)), np.linspace(0, 1, 44)[:, None] * fim * (NL2 - 1), .010, [pap, pap2, cos_, esc], 0, 3, 2, desloca=.003, pinta_=folhas(1.1, .85, 0))
# faixa da cintura: fecha o manto por cima da abertura
CIN = {"pelvis": .5, "spine_01": .5}; AN = np.linspace(-180, 180, 41); peca("faixa", fora_de(np.array([[tronco(g_, z, .016) for g_ in AN] for z in np.linspace(Z(1.075), Z(.985), 4)]), V(0, -.03, Z(1.03)), .012), vin, CIN, True)
peca("faixa_b", [tubo([tronco(g_, z, .026) for g_ in AN], [.0060], 6, .8) for z in (Z(1.075), Z(.985))], our, CIN, True)
# ---------------------------------------------------------------- botas vazias: cano alto que abre em cima
for l in "lr":
    n = "bota" + l; D[n].data.materials.clear(); D[n].data.materials.append(vin2); D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons)); b0 = h("ball_" + l) * [1, 1, 0]; f_ = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_)
    PB = pts(D[n]); PB = PB[PB[:, 2] < .057]; yb = (PB - b0) @ f_; y0b, y1b = yb.min(), yb.max(); q = lambda x, y, z: b0 + e_ * x + f_ * y + V(0, 0, z)
    for nome, ossinho, y0, y1, w0, w1 in (("sola_f", "ball_" + l, -.034, y1b + .004, .050, .040), ("sola_t", "foot_" + l, y0b - .004, -.025, .040, .050)):
        ys = np.linspace(y0, y1, 7); L_ = I(ys, [y0, (y0 + y1) / 2, y1], [w0 * .86, max(w0, w1), w1 * .72]); PP = [q(s * w, y, z) for z in (.006, -.038) for s, seq in ((1, zip(ys, L_)), (-1, list(zip(ys, L_))[::-1])) for y, w in seq]; m = 14
        peca(nome + l, (np.array(PP), [(i, (i + 1) % m, m + (i + 1) % m, m + i)[::-1] for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))[::-1]]), sol, ossinho)
    alisa(n, lambda P, l=l: suave(.115, .057, P[:, 2]) * suave(-.034, .022, (P - b0) @ f_), 40, .5); PB = pts(D[n]); PB = PB[(PB[:, 2] < .10) & ((PB - b0) @ f_ > -.022)]; lg = np.abs((PB - b0) @ e_).max(); cx_ = ((PB - b0) @ e_).max() + ((PB - b0) @ e_).min()
    peca("biqueira" + l, [(*bola(b0 + e_ * cx_ / 2 + f_ * (y1b * .14) + V(0, 0, .027), (lg * 1.04, y1b * .97, .052), 14, 9, (e_, f_, Z_)), 0)], our2, "ball_" + l, True)
    G_, c_ = membro(BC, "calf_" + l, .40, .93, -180, 180, 1., 25, 7, perfil=[.034, .024, .018, .016, .016, .016, .016]); peca("cano" + l, fora_de(G_, c_, .009, 0, 1, 0), [vin, esc], "calf_" + l, True); peca("aro_b" + l, tubo(G_[0], [.0085], 6, .9), our, "calf_" + l, True)
    peca("fundo_b" + l, [(np.vstack([G_[1], c_[1][:1]]), [(i, i + 1, 25) for i in range(24)], 0)], esc, "calf_" + l)
# ---------------------------------------------------------------- a gaveta: a mão agarra o puxador e a caixa inteira bate. Só existe enquanto o golpe dura
mad = mat("madeira", (.52, .30, .22)); mad2 = mat("madeira_e", (.24, .12, .13))
COM = {"cross": [2, 10], "gancho": [1, 7], "jump_punch": [1, 99]}      # ação: quadros em que ela está na mão
c, la, fr, pa = pega("r", ESC, so_em=list(COM)); osso_arma(c, "hand_r", "gaveta"); o = c + fr * .040; cx = lambda p, r, ch=.12: caixa(o + la * p[0] + fr * p[1] - pa * p[2], (la, fr, pa), r, ch); L_, F_, A_ = .150, .150, .070      # meia largura, meia fundura, meia altura
PG = [(*cx((0, 0, 0), (L_ + .012, .013, A_ + .014)), 0), (*cx((0, 2 * F_, 0), (L_, .010, A_)), 0), (*cx((0, F_, -A_), (L_, F_, .009)), 1)] + [(*cx((s * L_, F_, 0), (.010, F_, A_)), 0) for s in (1, -1)] + [(*cx((s * .078, F_, A_ * .10), (.006, F_ * .94, A_ * .9)), 1) for s in (1, -1)]
PG += [(*cx((0, .026 + i * .031, .012 + .016 * ((i * 5) % 3)), (L_ * .90, .0055, A_ * .94)), 2 + (i % 3 == 1)) for i in range(9)] + [(*tubo([c - la * .062 + fr * .034, c - la * .056, c, c + la * .056, c + la * .062 + fr * .034], [.0105], 7), 4)]
peca("gaveta", PG, [mad, mad2, pap, pap2, our], "gaveta"); aparece("gaveta", so_em=COM); osso_arma(o + fr * F_ * 1.7, "hand_r")
for k_, v_ in (("centro", o + fr * F_), ("eixo", fr), ("cima", -pa)): bpy.data.objects["gaveta"][k_] = [float(x) for x in v_]      # vigia_gaveta.py separa a caixa para o especial
M.cfg.update({"volta_em": {"getup": 3}, "solta_do_braco": ["saia_l", "saia_r"], "raios": {"quadril": (.128, .118), "barriga": (.126, .124), "peito": (.150, .120), "thigh_": (.098, .082), "calf_": (.092, .080), "foot_": (.076, .064), "upperarm_": (.082, .076), "lowerarm_": (.100, .096)}, "vento": {"idle": [0, 1.0, .15], "victory": [0, 1.2, .15], "intro": [0, 1.4, .3]}}); salva(sai)
