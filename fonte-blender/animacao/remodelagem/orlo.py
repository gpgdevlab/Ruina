"""ORLO, o bruxo de barro. Um oleiro o amassou falando sozinho, e o barro respondeu. A cabeça é um pote com tampa solta: os olhos são furos,
e a luz é a da palavra que ficou lá dentro. O corpo é de rolinhos de barro empilhados, com as mãos e os pés mergulhados em esmalte; nos ombros,
um manto de cacos de todo pote que já quebrou; calça larga, pano listrado atrás e uma rede com três potes nas costas. Corpo do Kobar, sem a roupa dele. A tampa tem osso próprio (tampa): quem a move é o orlo_tampa.py, depois de assenta.py.
uso: python orlo.py <kobar.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
ent, sai = sys.argv[1:3]; abre(ent, "orlo")
FICA = ["Corpo", "botal", "botar", "biqueiral", "biqueirar", "sola_fl", "sola_fr", "sola_tl", "sola_tr"]
tira(*[o.name for o in D if o.type == "MESH" and o.name not in FICA], exceto=FICA)
for m in list(bpy.data.materials):
    if m.name.startswith("kobar_"): m.name = "orlo_" + m.name[6:]
bpy.context.view_layer.objects.active = M.arm; M.arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
for b in list(M.arm.data.edit_bones):
    if b.name.startswith(("pano_", "lanca", "arma", "mart", "manto", "solto")): M.arm.data.edit_bones.remove(b)
bpy.ops.object.mode_set(mode="OBJECT")
bar = mat("barro", (.58, .27, .17)); bae = mat("barro_e", (.38, .17, .13)); cre = mat("creme", (.90, .82, .66)); pre = mat("preto", (.10, .07, .09)); esm = mat("esmalte", (.10, .34, .36)); pan = mat("pano", (.74, .52, .20)); pae = mat("pano_e", (.44, .24, .16))
cal = mat("calca", (.25, .17, .27)); cae = mat("calca_e", (.15, .10, .18)); cor = mat("corda", (.70, .56, .38)); esc = mat("escuro", (.03, .02, .03)); luz = mat("luz", (.80, 1., .35), 1.); sol = mat("sola", (.30, .15, .12))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 1
    if d[:4] == "hand" or d[:5] in ("index", "middl", "ring_", "pinky", "thumb"): return 3
    return 2 if d[:5] in ("thigh", "pelvi") else 0
pinta("Corpo", [bar, bae, cal, esm], cor_corpo)
BO = bvh("botal", "botar")
for l in "lr":
    borda_ = lambda c, x0=h("foot_" + l): .175 + .030 * math.sin(3.2 * math.atan2(c[1] - x0[1], c[0] - x0[0]) + 1.0); pinta("bota" + l, [bar, esm], lambda c, d: int(c[2] < borda_(c)))
    for n in ("biqueira" + l, "sola_f" + l, "sola_t" + l): D[n].data.materials.clear(); D[n].data.materials.append(esm); D[n].data.polygons.foreach_set("material_index", [0] * len(D[n].data.polygons))
    q = np.array([v.co for v in D["biqueira" + l].data.vertices]); sx = 1 if l == "l" else -1; x0, x1 = q[:, 0].min(), q[:, 0].max(); den, fo_ = (x0, x1) if sx > 0 else (x1, x0); yf = q[:, 1].min(); g = []      # quatro dedos de barro na ponta do pé
    for u, r, y in ((.17, .027, .000), (.42, .022, .000), (.64, .020, .008), (.84, .018, .020)): g.append((*bola((den + (fo_ - den) * u, yf + y, .014), (r * .95, r * 1.45, r), 10, 7), 0))
    peca("dedos" + l, g, [esm], "ball_" + l, True)
PT = pele_de("Corpo"); C.corpo = BC = bvh("Corpo"); C.tr = so_tronco("Corpo")
# ---------------------------------------------------------------- a cabeça: um pote torneado. A pele dele é uma função (ângulo, altura), e tudo que é rosto é colado nela
EY = -.058; AZ = -13; ALT = lambda z: 1.548 + (np.asarray(z) - 1.548) * 1.19; PF = np.array([(1.560, .070), (1.585, .104), (1.615, .136), (1.650, .157), (1.690, .167), (1.730, .163), (1.765, .147), (1.795, .122), (1.820, .102), (1.838, .099), (1.856, .111), (1.874, .130), (1.888, .141)])
PF[:, 1] *= 1.28; raio = lambda z: float(np.interp(z, PF[:, 0], PF[:, 1]))
def sup(a, z, e=0.):
    """ponto na pele do pote: a = graus a partir da frente (positivo = lado de longe da câmera)"""
    f = math.radians(a + AZ); r = raio(z) + e; return V(math.sin(f) * r, EY - math.cos(f) * r, ALT(z))
AA = np.linspace(-180, 180, 73); ZZ = np.unique(np.concatenate([np.linspace(1.560, 1.888, 34), PF[:, 0]]))
def tinta(a, z):
    """a pintura: máscara creme em volta dos olhos, faixa de degraus no ombro do pote e boca vermelha escura"""
    k = abs(a)
    if z > 1.868: return 1
    if 1.764 < z < 1.812:
        p = (a + 180) % 45; alto = 1.774 if p < 15 else 1.790 if p < 30 else 1.806      # degraus: sobe um, sobe outro, cai
        return 3 if z < alto else 2
    if 1.668 < z < 1.752 and k < 88 - 340 * abs(z - 1.712): return 2      # olheiras que afinam para os lados
    return 1 if z < 1.60 else 0
G = np.array([[sup(a, z) for a in AA] for z in ZZ]); m_, n_ = G.shape[:2]; FA = [[], [], [], []]
for j in range(m_ - 1):
    for i in range(n_ - 1): FA[tinta((AA[i] + AA[i + 1]) / 2, (ZZ[j] + ZZ[j + 1]) / 2)].append((j * n_ + i, j * n_ + i + 1, (j + 1) * n_ + i + 1, (j + 1) * n_ + i))
dentro = np.array([[V(math.sin(math.radians(a)) * r * 1.28, EY - math.cos(math.radians(a)) * r * 1.28, ALT(z)) for a in AA] for z, r in ((1.888, .141), (1.895, .134), (1.886, .118), (1.850, .086), (1.815, .070), (1.812, .001))])
nd = [(j * n_ + i, j * n_ + i + 1, (j + 1) * n_ + i + 1, (j + 1) * n_ + i) for j in range(5) for i in range(n_ - 1)]; VG = G.reshape(-1, 3); VD = dentro.reshape(-1, 3)
peca("pote", [(VG, f, k) for k, f in enumerate(FA) if f] + [(VD, nd[:2 * (n_ - 1)], 3), (VD, nd[2 * (n_ - 1):4 * (n_ - 1)], 4), (VD, nd[4 * (n_ - 1):], 5)], [bar, bae, cre, pre, esc, luz], "head", True)
def argola(a, z, ra, rz, e, n=22): return [sup(a + ra * math.cos(f), z + rz * math.sin(f), e) for f in np.linspace(0, 2 * math.pi, n)]
def tampo(a, z, ra, rz, e, n=22):
    P = np.array([sup(a, z, e + .003)] + argola(a, z, ra, rz, e, n)[:-1]); return P, [(0, 1 + i, 1 + (i + 1) % (n - 1)) for i in range(n - 1)] + [(0, 1 + (i + 1) % (n - 1), 1 + i) for i in range(n - 1)]
for s, n in ((-1, "r"), (1, "l")):
    a, z = s * 32, 1.710; peca("aro_" + n, tubo(argola(a, z, 17.5, .043, .004), [.0105], 6), bar, "head", True); peca("orbita_" + n, tampo(a, z, 15.5, .038, .005), esc, "head"); peca("olho_" + n, tampo(a - s * 1.5, z, 10.5, .0265, .010), luz, "head")
peca("cenho", [(*tubo([sup(a, 1.760 + .012 * math.cos(math.radians(a * 1.7)) - .010 * (abs(a) < 6), .006) for a in np.linspace(-64, 64, 23)], [.006, .011, .012, .011, .006], 7), 0), (*tubo([sup(0, z, e) for z, e in ((1.766, .006), (1.735, .012), (1.705, .018), (1.680, .020), (1.668, .004))], [.010, .010, .012, .015, .008], 7), 0)], bar, "head", True)
peca("boca", tampo(0, 1.636, 9.5, .0085, .005), esc, "head")
for s, n in ((-1, "r"), (1, "l")):      # alças: as orelhas dele
    p0, p1 = sup(s * 128, 1.808, -.006), sup(s * 132, 1.690, -.004); fo = V(s * math.sin(math.radians(130 + s * AZ)), -math.cos(math.radians(130 + s * AZ)), 0); peca("alca_" + n, tubo(cubica(p0, p0 + fo * .100 + V(0, 0, .040), p1 + fo * .105 + V(0, 0, .010), p1, 13), [.021, .019, .018, .019, .022], 7), bar, "head", True)
    q = p0 * .4 + p1 * .6 + fo * .078; peca("no_" + n, [(*tubo([q + V(0, -.012 + .024 * u, .004 * math.sin(u * 6)) for u in np.linspace(0, 1, 5)], [.021], 7), 0), (*tubo([q, q + V(s * .006, .004, -.040), q + V(s * .004, .010, -.078)], [.009, .008, .013], 6), 0)], cor, "head", True)
zt = float(ALT(1.888)); ct = V(0, EY + .128, zt); osso_arma(ct, "head", "tampa"); lid = V(0, EY, zt)
TP = np.array([(.0, .136), (.012, .142), (.036, .134), (.066, .108), (.090, .070), (.102, .036), (.106, .022)]); P, F_ = torno(lid, (0, 0, 1), [tuple(x) for x in TP], 36)
def fx(f): z = P[list(f)].mean(0)[2] - zt; return 2 if z > .072 else 1 if len(f) == 4 and .040 < z < .066 and int(f[0] % 36) % 6 < 3 else 0      # esmalte escorrido em cima, dentes creme em volta
peca("tampa", [(P, [f for f in F_ if fx(f) == k], k) for k in (0, 1, 2)] + [(*tubo([lid + V(.030 * (1 - u) * math.cos(u * 11), .030 * (1 - u) * math.sin(u * 11), .106 + .055 * u) for u in np.linspace(0, 1, 16)], [.021, .019, .012], 7), 2)], [bar, cre, esm], "tampa", True); osso_arma(sup(0, 1.79, .03), "head", "testa")
M.cfg["tampa"] = dict(c=ct.tolist())
# ---------------------------------------------------------------- pescoço, manto de cacos, rolinhos do corpo e pintura
peca("rodilha", [(*tubo([V(.090 * k * math.cos(f), -.036 + .086 * k * math.sin(f), z) for f in np.linspace(0, 2 * math.pi, 33)], [.022], 8, .9), i) for i, (k, z) in enumerate(((1.0, 1.535), (.86, 1.562)))], [bar, bae], {"spine_03": .5, "neck_01": .5}, True)
rs = np.random.RandomState(7); T_ = []; CZ = V(0, -.034, 0)
CO = V(0, -.030, 1.385); PERF = []
for g_ in range(0, 361, 6):      # perfil do corpo em cada direção: do pescoço para baixo, por cima do ombro
    f = math.radians(g_); ln = []
    for el in np.radians(np.linspace(74, -34, 40)): d = V(math.cos(f) * math.cos(el), math.sin(f) * math.cos(el), math.sin(el)); q = BC.ray_cast(Vector(CO + d * .60), Vector(-d)); r = (np.array(q[0]) - CO) @ d if q[0] else -1; ln += [CO + d * min(r, .30)] if r > .05 else []
    ln = np.array([x for x in ln if x[2] < 1.625]); r_ = np.array([np.linalg.norm((x - CO)[:2]) for x in ln]); ln = ln[int(np.argmax(r_ > .078)):]
    for _ in range(3): ln[1:-1] = (ln[:-2] + 2 * ln[1:-1] + ln[2:]) / 4
    PERF.append((np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ln, axis=0), axis=1))]), ln))
def manto(f, u):
    """superfície do manto: u = 0 no pescoço, 1 na beira, medido por cima do corpo. Mais comprido em cima dos ombros"""
    g_ = (math.degrees(f) % 360) / 6; k = int(g_) % 60; w = g_ - int(g_); s_ = max(0., u) * (.165 + .035 * abs(math.cos(f)) ** 2); at = lambda j: V(*[np.interp(s_, PERF[j][0], PERF[j][1][:, c]) for c in range(3)]); p = at(k) * (1 - w) + at(k + 1) * w; return p + un(p - CO) * .010
nf = 49; G = np.array([[manto(f, u) for f in np.linspace(0, 2 * math.pi, nf)] for u in np.linspace(0, .86, 7)]); PM = pele_de("Corpo", mistura=({"spine_03": 1.}, .40)); peca("forro", fora_de(G, V(0, -.03, 1.30), .010), cae, PM, True)
for fila, (n, u0, u1) in enumerate(((13, .02, .42), (18, .30, .74), (22, .60, 1.06))):      # cacos em três fileiras, a de cima por cima da de baixo
    for i in range(n):
        f = 2 * math.pi * (i + .5 * (fila % 2)) / n + rs.uniform(-.05, .05); w = math.pi / n * 1.14; k = rs.uniform(.92, 1.08); bico = rs.uniform(-.5, .5); al = .020 - .006 * fila
        ps = [(-w * .92, u0), (w * .92, u0 + rs.uniform(-.02, .02)), (w * rs.uniform(.80, 1.05), u0 + (u1 - u0) * rs.uniform(.55, .80)), (w * bico, u0 + (u1 - u0) * k), (-w * rs.uniform(.80, 1.05), u0 + (u1 - u0) * rs.uniform(.55, .80))]
        X = np.array([manto(f + a, u) for a, u in ps]); X = X + np.array([un(x - CO) * (al + .012 * (u - u0) / (u1 - u0)) for x, (a, u) in zip(X, ps)]); c = X.mean(0); nn = un(np.cross(X[1] - X[0], X[3] - X[0])); nn = nn if nn[2] > 0 or nn @ (c - V(0, -.03, 1.3)) > 0 else -nn; m = 5
        Y = np.vstack([X + nn * .006, X - nn * .008]); T_.append((Y, [tuple(range(m)), tuple(range(m, 2 * m))[::-1]] + [(j, m + j, m + (j + 1) % m, (j + 1) % m) for j in range(m)], (0, 1, 3, 0, 2, 1, 0, 3)[(i * 3 + fila * 2) % 8]))
peca("cacos", T_, [bar, cre, pre, esm], PM)
for i, z in enumerate(np.arange(1.095, 1.345, .031)): peca("rolo%d" % i, tubo([tronco(a, z + .004 * math.sin(math.radians(a * 2 + 70 * i)), -.002) for a in np.linspace(-180, 180, 41)], [.0165], 7, .7), bar if i % 4 else cre, PT, True)      # o corpo é de rolinhos empilhados
for l in "lr":
    for i, (s0, s1, m) in enumerate(((.42, .52, bar), (.54, .64, cre), (.66, .76, bar), (.78, .88, bar))): anel_perna("faixa%d%s" % (i, l), "upperarm_" + l, s0, s1, .012, m)
    G_, c_ = membro(BC, "lowerarm_" + l, .16, .97, -180, 180, .012, 25, 9, perfil=[.9, 1.5, 1.9, 2.0, 1.8, 1.5, 1.3, 1.5, 2.1]); P_ = fora_de(G_, c_, .010); nn_ = 25; mol = lambda f, V_: int((sum(v % (9 * nn_) // nn_ for v in f) / len(f)) > 5.0 + 1.1 * math.sin(2 * math.pi * 3 * (sum(v % nn_ for v in f) / len(f)) / nn_)); peca("braco" + l, [(V_, [f for f in F if mol(f, V_) == k], k) for V_, F, _ in P_ for k in (0, 1) if any(mol(f, V_) == k for f in F)], [bar, esm], "lowerarm_" + l, True)      # antebraço grosso de pote
    for i, (s0, s1, e, m) in enumerate(((.24, .33, .026, cre), (.38, .43, .028, pre), (.90, .98, .030, esm))): G_, c_ = membro(BC, "lowerarm_" + l, s0, s1, -180, 180, e, 25, 3); peca("friso%d%s" % (i, l), fora_de(G_, c_, .005), m, "lowerarm_" + l, True)
    for i, (s0, s1, m) in enumerate(((.36, .42, cre), (.46, .50, pre))): anel_perna("canela%d%s" % (i, l), "calf_" + l, s0, s1, .008, m, BO)
# ---------------------------------------------------------------- calça larga até o joelho, presa com corda
for l in "lr":
    G = []; N = 29; ANG = np.radians(np.linspace(0, 360, N))
    for osso, ss in (("thigh_" + l, np.linspace(.02, .98, 10)), ("calf_" + l, np.linspace(.08, .28, 4))):
        for s in ss:
            q = (s if osso[0] == "t" else 1 + s) / 1.28; e = .012 + .052 * math.sin(math.pi * min(1, q * 1.02) ** 1.3) ** .8 ; r = membro(BC, osso, s, s + .001, -180, 180, e, N, 2)[0][0]; c0 = r.mean(0); G.append(c0 + (r - c0) * (1 + (.030 + .060 * q) * np.sin(ANG * 8 + .6 + 1.4 * q) + .035 * np.sin(q * 17 + ANG * 2))[:, None])
    G = np.array(G); peca("calca" + l, fora_de(G, G.mean(1, keepdims=True), .008), cal, PT, True); anel_perna("barra" + l, "calf_" + l, .24, .34, .018, cor)
AN = np.linspace(-180, 180, 41); cinta_ = lambda z0, z1, e: np.array([[tronco(g_, z, e) for g_ in AN] for z in np.linspace(z1, z0, 4)]); CIN = {"pelvis": .5, "spine_01": .5}
for i, (z0, z1, e, m) in enumerate(((.985, 1.075, .018, cae), (1.010, 1.028, .030, cor), (1.036, 1.054, .030, cor))): peca("cinto%d" % i, fora_de(cinta_(z0, z1, e), V(0, -.03, 1.04), .012), m, CIN, True)
# ---------------------------------------------------------------- pano listrado: atrás e dos dois lados. Nada na frente, para a perna ficar livre
def COX(p): k = float(suave(1.0, .62, p[2])) * .75; e = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * e, "thigh_r": k * (1 - e)}
NC, NL, comp, r0 = 13, 8, .36, .022; G = [[elipse(g_, 1.030 - comp * q, .150 + r0 + .10 * q, .138 + r0 + .10 * q, -.028) for g_ in np.linspace(-22, 202, NC)] for q in np.linspace(0, 1, NL)]
pano("saiote", G, "pelvis", COX, [1, .60, .16, .05, .015, .005, 0, 0], folga=.014 + r0, vento=.6, bate=("tronco", "pernas"), peso=1.6, dobra=.12, dentro=.25, inercia=.20, macio=True)
for i, (u0, u1, L_) in enumerate(((0, 3.3, .78), (8.7, 12, .78), (2.4, 6.3, 1.), (5.7, 9.6, .94))):      # quatro tiras largas que acabam em ponta, as do meio por cima
    q = np.linspace(0, 1, 18)[:, None]; x = np.linspace(0, 1, 9); fim = L_ * (1 - .20 * np.abs(x * 2 - 1)); U = np.tile(u0 + (u1 - u0) * x, (18, 1)); Q = q * fim * (NL - 1)
    veste("saiote", "tira%d" % i, U, Q, .009, [pan, pae, cre, cae], 0, 3, 3, desloca=.004 + .009 * (i > 1) + .004 * (i % 2), pinta_=lambda u, q, L_=L_: 2 if .60 < q / 7 / L_ < .68 else 1 if .72 < q / 7 / L_ < .80 or q / 7 / L_ < .10 else 0)
# ---------------------------------------------------------------- a rede com três potes nas costas
def potinho(c, k, ex, m0, m1): P, F_ = torno(c, ex, [(-.052 * k, .024 * k), (-.040 * k, .046 * k), (-.012 * k, .060 * k), (.018 * k, .050 * k), (.036 * k, .030 * k), (.046 * k, .031 * k), (.058 * k, .044 * k)], 16); a = [f for f in F_ if len(f) == 4 and abs(((P[list(f)] - c) @ un(ex)).mean() - .003 * k) < .016 * k]; return [(P, [f for f in F_ if f not in a], m0), (P, a, m1)]
b0 = lambda a, z, e: tronco(a, z, e); PO = [(b0(114, 1.275, .088), 1.05, (.25, .1, 1)), (b0(64, 1.280, .084), .95, (-.25, .1, 1)), (b0(90, 1.155, .092), 1.15, (0, .1, 1))]; PP = []
for i, (c, k, ex) in enumerate(PO): PP += potinho(c, k, ex, (0, 1, 0)[i], (1, 2, 2)[i]); PP += [(*tubo([c + V(.063 * k * math.cos(f), .063 * k * math.sin(f), .012 * math.sin(3 * f)) for f in np.linspace(0, 2 * math.pi, 15)], [.006], 5), 3), (*tubo([b0((118, 62, 92)[i], c[2] + .10, .012), c + V(0, 0, .05 * k)], [.008], 5), 3)]
peca("potes", PP, [bar, cre, pre, cor], "spine_02", True)
peca("alcas", [(*tubo([tronco(a, z, .008) for a, z in L], [.0125], 6, .6), 0) for L in (((112, 1.44), (150, 1.46), (178, 1.43), (-160, 1.36), (-135, 1.27), (-112, 1.17), (-92, 1.08)), ((95, 1.12), (130, 1.10), (165, 1.08), (-170, 1.075)))], cor, PT, True)
M.cfg.update({"raios": {"thigh_": (.158, .150), "calf_": (.115, .095)}, "solta_do_braco": ["saiote"], "vento": {"idle": [0, .7, .1], "victory": [0, .9, .1], "intro": [0, 1.0, .3]}}); salva(sai)
