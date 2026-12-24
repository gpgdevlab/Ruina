"""As skins do KOBAR com modelo próprio: roupa, cabelo e lança de cada uma. O corpo, o rosto, as botas e a pegada são os do kobar.py,
que é lido em trechos (cada "# ------" dele é um); a lança tem o mesmo tamanho, para o golpe acertar igual.
uso: python kobar_skins.py <futurista|pescador|manto|gelo> <thor.blend> <saida.blend>"""
import sys, re, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
SK, _e, _s = sys.argv[1:4]; sys.argv = ["kobar.py", _e, _s]
T = re.split(r"(?m)^(?=# -{20,})", open(A + "/kobar.py").read().replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", "pass")); g = globals()
CORPO, ROSTO, DREADS, TRAJE, CINTO, BOTAS, JAQUETA, LANCA = range(8)
def troca(k, *pares):
    for a, b in pares: assert a in T[k], (k, a); T[k] = T[k].replace(a, b)
def roda(k, ini=None, fim=None):
    """o trecho k inteiro ou só as linhas entre os dois textos"""
    x = T[k]; a = x.index(ini) if ini else 0; b = x.index(fim, a) if fim else len(x); exec(compile(x[a:b], "kobar[%d]" % k, "exec"), g)
NU = SK in ("pescador", "manto")
troca(ROSTO, ('apaga("cabeca", pts(D["cabeca"])[:, 2] < 1.617)', 'apaga("cabeca", pts(D["cabeca"])[:, 2] < 1.596)'))      # sem os dreads o pescoço aparece: a cabeça desce até dentro da gola
roda(CORPO)
# as cores que valem são as rampas do pxchar_kobar.py; estas só ajudam a olhar o modelo
cal = mat("calca", (.08, .07, .13) if SK == "manto" else (.10, .30, .32)); cal2 = mat("calca_e", (.06, .18, .20)); cor = mat("corda", (.72, .58, .36)); pel_ = mat("pelo", (.86, .84, .80)); len_ = mat("lente", (.75, .36, .10))
for n_, c_ in dict(futurista=dict(traje=(.05, .06, .07), painel=(.10, .11, .13), linha=(.25, .95, .62), jaqueta=(.78, .80, .82), jaqueta_e=(.40, .43, .48), forro=(.10, .11, .13), couro=(.62, .64, .68), sola=(.12, .13, .15), madeira=(.12, .13, .15), faixa=(.40, .43, .48)),
    manto=dict(jaqueta=(.36, .05, .10), jaqueta_e=(.80, .56, .16), forro=(.07, .05, .10), linha=(.85, .62, .20), lamina=(.85, .62, .20), madeira=(.07, .05, .05), faixa=(.85, .62, .20)),
    pescador=dict(jaqueta=(.70, .16, .10), madeira=(.42, .28, .16), couro=(.14, .16, .19), forro=(.16, .09, .06)), gelo=dict(traje=(.10, .13, .20), painel=(.18, .24, .34), jaqueta=(.30, .46, .62), jaqueta_e=(.15, .26, .40), linha=(.90, .88, .84), faixa=(.86, .84, .80), lamina=(.62, .88, .98), madeira=(.55, .50, .46), sola=(.16, .16, .18)))[SK].items(): mat(n_, c_)
troca(TRAJE, ('peca("gola_t", fora_de(GG, V(0, -.03, 1.58)', 'GG = gola(.12, .97, .010); peca("gola_t", fora_de(GG, EIXO'))
MAT_ = {m.name.split("_", 1)[1]: m for m in bpy.data.materials if m.name.startswith("kobar_") and "." not in m.name}
if SK == "futurista": pinta("Corpo", [pele, tra, pai_], lambda c, d: 1 if d == "neck_01" else cor_corpo(c, d))      # gola fechada até o queixo
if NU or SK == "gelo":
    def cor_da_pele(c, d):
        if d in ("head", "neck_01"): return 0
        if d[:4] in MAO: return 2 if SK == "gelo" else 0
        if NU: return 1 if d[:5] in ("pelvi", "thigh") or (d[:4] == "calf" and SK == "manto") else 0
        return 1
    pinta("Corpo", [pele, cal if NU else tra, cou], cor_da_pele)
# o corpo termina num corte reto, alto e largo no trapézio: desce, para o ombro chegar inclinado no pescoço
o = D["Corpo"]; P = pts(o); r_ = np.hypot(P[:, 0], P[:, 1] + .045); k_ = suave(.066, .092, r_); P[:, 2] -= np.maximum(0, P[:, 2] - 1.530) * .55 * k_; o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()
roda(ROSTO)
o = D["cabeca"]; P = pts(o); k_ = (suave(1.660, 1.605, P[:, 2]) * suave(-.085, -.045, P[:, 1]))[:, None] * .30; P[:, :2] += (np.array([0, -.055]) - P[:, :2]) * k_; o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()      # e a nuca entra na gola
# ---------------------------------------------------------------- cabelo
CR_ = V(0, -.070, 1.765); B_ = bvh("cabeca"); roda(DREADS, "def couro_cab", "LIN ="); roda(DREADS, "LIN =", "for el in (90"); roda(DREADS, "def dread", "H = []; j = 0"); an = np.linspace(-180, 180, 37); ZF = lambda az: 1.788 + .022 * math.cos(math.radians(az))
def testa(az, z, e): a = math.radians(az); d = V(math.sin(a), -math.cos(a), 0); q = B_.ray_cast(Vector(V(0, -.070, z) + d * .4), Vector(-d)); return np.array(q[0]) + d * e
def touca_(e, nome="cabelo_b", m=None):
    """cabelo rente, da linha do couro cabeludo para cima"""
    G = []
    for el in (90, 76, 62, 50, 40, 28, 14, 0, -12, -22):
        ln = []
        for az in range(-180, 181, 6): lim = I(abs(az), *LIN); p, d = couro_cab(az, max(el, lim)); ln.append(p + d * (e * min(1, max(0, (max(el, lim) - lim) / 14)) ** .5 - .003 * (el <= lim)))
        G.append(ln)
    return peca(nome, placa(np.array(G), .005), m or cab, "head", True)
def cordas(nome, H): V_, F_, m = [], [], []; peca(nome, [(x["V"], [tuple(f) for f, y in zip(x["F"], x["m"]) if y == k], k) for x in H for k in set(x["m"])], [cab, cac, pon, con], "head", True)
if SK == "futurista":      # lados raspados; os dreads de cima vão para um coque alto e caem atrás, soltos
    touca_(.004); H = []; no = V(0, .030, 1.915)
    for i in range(17):
        az = -64 + 128 * i / 10 if i < 11 else -180 + (i - 11) * 60; a, d = couro_cab(az, (50 if i < 11 else 56) + rg.uniform(-3, 5)); H.append(dread(cubica(a - d * .005, a + d * .024 + V(0, .02, .01), no + V(a[0] * .35, -.04, .012), no, 12), .0120, i % 3 == 0))
    cordas("dreads_c", H); H = []
    for i in range(16):
        f = i * 2 * math.pi / 16; r = V(math.cos(f), math.sin(f), 0); H.append(dread(cubica(no, no + r * .034 + V(0, .015, .050), no + r * .058 + V(0, .055, .015), no + r * .052 + V(0, .090, -.13 - .11 * rg.random()), 12), .0112 * rg.uniform(.9, 1.15), i % 2, rg.uniform(.6, .8) if i % 4 == 0 else None, claro=.86 if i % 3 == 0 else 1.3))
    fios("dreads", H, [cab, cac, pon, lin], linhas=5, prende=(1, .45, .10, .045, .03), bola_=(V(0, -.072, 1.752), .100), vento=.6, peso=1.25, dobra=.4)
    peca("anel_c", [torno(no + V(0, -.004, -.004), V(0, .35, 1), [(-.013, .036), (-.010, .043), (.010, .043), (.013, .036)], 16)], lin, "head", True)
    peca("visor", placa(np.array([[testa(az, 1.802 + dz + .008 * math.cos(math.radians(az)), .012) for az in np.linspace(-84, 84, 27)] for dz in (.011, 0, -.011)]), .007), [dob], "head", True); peca("visor_b", placa(np.array([[testa(az, 1.802 + dz + .008 * math.cos(math.radians(az)), .009) for az in np.linspace(-88, 88, 27)] for dz in (.018, 0, -.018)]), .007), [pai_], "head", True)
elif SK == "pescador":      # tranças rentes, da testa à nuca, com as pontas soltas atrás
    touca_(.003); H = []
    for i, fi in enumerate(np.linspace(-82, 82, 9)):
        f = math.radians(fi); up = V(math.sin(f), 0, math.cos(f)); X = []
        for ps in np.radians(np.linspace(8, 172, 26)):
            d = un(V(0, -math.cos(ps), 0) + up * math.sin(ps)); az, el = math.degrees(math.atan2(d[0], -d[1])), math.degrees(math.asin(d[2]))
            if el < I(abs(az), *LIN) + 3 or (len(X) and el < -8): continue
            q = B_.ray_cast(Vector(CR_ + d * .4), Vector(-d)); X.append(np.array(q[0]) + d * .0085)
        e = X[-1]; c = .050 + .035 * (i % 2) + .02 * rg.random(); X += [e + V(-e[0] * .10, .014, -c * .35), e + V(-e[0] * .20, .018, -c * .7), e + V(-e[0] * .25, .012, -c)]; H.append(dread(X, .0098, 1, .93 if i % 2 == 0 else None))
    cordas("dreads", H)
elif SK == "manto":      # black power, com a faixa de ouro na testa
    LB = ([0, 25, 45, 60, 72, 84, 100, 180], [38, 38, 36, 28, 12, -6, -12, -22]); G = []
    for el in (90, 80, 68, 56, 44, 32, 20, 8, -6, -18):
        ln = []
        for az in range(-180, 181, 8): lim = I(abs(az), *LB); a_, d = couro_cab(az, max(el, lim)); k = min(1, max(0, (el - lim) / 16)) ** .5; ln.append(a_ + d * (.066 * k * (1 + .05 * rg.uniform(-1, 1)) - .003 * (k == 0)) + V(0, .010 * k, .016 * k))
        ln[-1] = ln[0]; G.append(ln)
    peca("cabelo_b", placa(np.array(G), .006), cab, "head", True); H = []
    for el in range(-14, 90, 5):
        for az in np.arange(-180, 180, 10.5 / max(.25, math.cos(math.radians(el)))):
            if el < I(abs(az), *LB) + 3: continue
            a_, d = couro_cab(az + rg.uniform(-6, 6), el + rg.uniform(-3, 3)); r = .015 * rg.uniform(.8, 1.2); H.append((*bola(a_ + d * .066 + V(0, .010, .015), (r, r, r), 6, 5), int(rg.random() < .28)))
    peca("crespo", H, [cab, cac], "head", True); peca("faixa_t", fora_de(np.array([[testa(az, ZF(az) + dz, .012) for az in an] for dz in (.012, 0, -.012)]), CR_, .008, 0, 0, 1), [lin, jae], "head", True); peca("gema", bola(testa(0, 1.811, .018), (.011, .009, .015), 8, 6), dob, "head", True)
else:      # capuz levantado com pele na boca, franja de dreads curtos e óculos de neve na testa
    touca_(.012); H = []
    for i, az in enumerate((-60, -46, -32, -17, -2, 13, 28, 42, 56)): a, d = couro_cab(az, 48); s = 1 if az > 0 else -1; H.append(dread(cubica(a - d * .004, a + d * .026, a + d * .040 + V(.018 * s, -.008, -.026), a + d * .026 + V(.030 * s, -.004, -.046 - .012 * (i % 3)), 10), .0108, i % 2, .75 if i % 4 == 1 else None))
    cordas("dreads", H); G = []
    for q in np.linspace(0, 1, 12):
        a_ = math.pi * (.004 + .616 * q); r = .124 * math.sin(a_) ** .85; ln = []
        for f in np.linspace(-1, 1, 27) * (3.14 - .54 * suave(.55, 1, q)): alto = .5 + .5 * math.cos(f); ln.append(V(math.sin(f) * r * .92, -.050 + math.cos(a_) * .150 * (1. if a_ < math.pi / 2 else .30 + .95 * alto), 1.775 + math.cos(f) * r * (1.06 if math.cos(f) > 0 else 1.42) + .030 * (1 - q) ** 2 * -1 - .010 * q))
        G.append(ln)
    peca("capuz_a", placa(np.array(G), .013, 0, 1, 0), [jaq, jae], "head", True); b_ = np.array(G[-1]); peca("costura", tubo([G[i][13] + V(0, .004, .008) for i in range(1, 11)], [.006], 5), lin, "head", True)
    def tufo(L_, r): return [(*bola(np.array(q) + rg.uniform(-.005, .005, 3), (r * rg.uniform(.8, 1.2),) * 3, 6, 5), 0) for q in L_]
    peca("pele_c", tufo([[I(u, np.arange(27), b_[:, c]) for c in range(3)] for u in np.linspace(0, 26, 58)], .020), pel_, "head", True)
    peca("oculos", placa(np.array([[testa(az, 1.806 + dz, .026) for az in np.linspace(-44, 44, 17)] for dz in (.015, 0, -.015)]), .012, 0, 1, 1), [len_, cou], "head", True); peca("tira_o", placa(np.array([[testa(az, 1.806 + dz, .019) for az in np.linspace(-80, 80, 25)] for dz in (.022, 0, -.022)]), .010), cou, "head", True)
# ---------------------------------------------------------------- pescoço: uma peça só, por cima das bordas em que o corpo e a cabeça se encontram (sem os dreads elas aparecem)
C.corpo = bvh("Corpo"); C.tr = so_tronco("Corpo"); PT = pele_de("Corpo"); BC = C.corpo; roda(TRAJE, "BN =", "AG ="); AN = np.linspace(-180, 180, 41)
def macio(G, na_volta, no_alto):
    for _ in range(na_volta): R_ = G[:, :-1]; R_ = .25 * np.roll(R_, 1, 1) + .5 * R_ + .25 * np.roll(R_, -1, 1); G = np.concatenate([R_, R_[:, :1]], 1)
    for _ in range(no_alto): G[1:-1] = .25 * G[:-2] + .5 * G[1:-1] + .25 * G[2:]
    return G
QU = lambda az: .5 - .5 * math.cos(math.radians(az))      # 0 na frente, 1 na nuca
def beira():
    """onde o corpo acaba, em volta do pescoço: raio e altura para cada ângulo"""
    me = D["Corpo"].data; P = pts(D["Corpo"]); n = {}
    for f in me.polygons:
        for e in f.edge_keys: n[e] = n.get(e, 0) + 1
    v = [x for x in {x for e, k in n.items() if k == 1 for x in e} if P[x, 2] > 1.50 and abs(P[x, 0]) < .20]; a = np.degrees(np.arctan2(P[v, 0], -(P[v, 1] + .045))); r = np.hypot(P[v, 0], P[v, 1] + .045)
    d = lambda az: np.abs((a - az + 180) % 360 - 180); ln = [np.exp(-(d(az) / 9) ** 2) for az in AN]; return np.array([max(r[d(az) < 10].max(initial=0), (w @ r) / w.sum()) for az, w in zip(AN, ln)]), np.array([(w @ P[v, 2]) / w.sum() for w in ln])
RB, ZB = beira(); L_ = []
for u in (-.16, 0, .15, .3, .45, .6, .75, .88, 1.):
    ln = []
    for k, az in enumerate(AN): a = math.radians(az); q_ = QU(az); r1, z1 = .054 - .010 * q_, 1.628 + .040 * q_; r = RB[k] + (r1 - RB[k]) * u - (.012 * (1 - q_) if u < 0 else 0); z = ZB[k] - .004 + (z1 - ZB[k]) * (max(0, u) ** 1.7) - (.012 if u < 0 else 0); ln.append(V(math.sin(a) * r, -.045 - math.cos(a) * r, z))
    L_.append(ln)
GP = macio(np.array(L_), 1, 1); EIXO = V(0, -.045, 1.60); pp = lambda p: {"head": float(suave(1.62, 1.67, p[2])) * .6, "neck_01": 1 - float(suave(1.62, 1.67, p[2])) * .6 - float(suave(1.605, 1.565, p[2])) * .85, "spine_03": float(suave(1.605, 1.565, p[2])) * .85}
peca("pescoco", fora_de(GP, EIXO, .003, 0, 0, 1), {"futurista": tra, "gelo": jaq}.get(SK, pele), pp, True)
def gola(u0, u1, e, n=6):
    """faixa que abraça o pescoço, de u0 (ombro) a u1 (queixo), a e metros da pele"""
    G = np.array([[I(u, np.linspace(0, 1, len(GP)), GP[:, k, c]) for c in range(3)] for u in np.linspace(u1, u0, n) for k in range(len(AN))]).reshape(n, len(AN), 3); d = G - EIXO; d[:, :, 2] = np.maximum(d[:, :, 2], 0) * .5; return G + un(d) * e + [0, 0, e * .35]
# ---------------------------------------------------------------- tronco
if NU:
    roda(TRAJE, "def na_perna", "for l in")
    if SK == "pescador": peca("gola_t", fora_de(gola(.02, .92, .014), EIXO, .013, 0, 0, 1), jaq, {"neck_01": .6, "spine_03": .4}, True)
else: roda(TRAJE)
if SK == "pescador": roda(CINTO, "CIN =", 'peca("cinto"')
else: roda(CINTO)
if SK == "futurista": troca(BOTAS, ("np.arange(.44, .80, .062)", "np.arange(.44, .46, .062)"), ("np.arange(.24, .94, .098)", "()"))
if SK == "pescador": troca(BOTAS, ("np.arange(.44, .80, .062)", "np.arange(.50, .56, .062)"), ("np.arange(.24, .94, .098)", "()"))
if SK == "manto": troca(BOTAS, ("np.arange(.44, .80, .062)", "np.arange(.60, .80, .062)"), ("np.arange(.24, .94, .098)", "np.arange(.62, .94, .098)"))
roda(BOTAS)
def molda(nome, osso, l, s0, s1, g0, g1, e, m, esp=.010, perfil=(.6, 1.1, 1.2, 1.2, 1.1, .7), pesos=None, sup=None): G_, c_ = membro(sup or bvh("Corpo", "bota" + l), osso + l, s0, s1, g0, g1, e, 25 if g1 - g0 > 300 else 13, len(perfil), perfil=list(perfil)); return peca(nome + l, fora_de(G_, c_, esp, 0, 0, 1), m, pesos or osso + l, True)
def debrum(nome, L_, r, m, pesos=None): peca(nome, tubo(L_, [r], 6, .7), m, pesos or PT, True)
def na_frente(x, z, s=1, e=.012, B=None): q = (B or C.corpo).ray_cast(Vector((x, -.5 * s, z)), Vector((0, s, 0))); return V(x, (q[0].y if q[0] is not None else 0) - s * e, z)
if SK == "futurista":      # casaco rígido fechado, ombreira em casca, peitoral, antebraço e perna em placas
    troca(JAQUETA, ("[.092, .076, .058, .050]", "[.022, .016, .012, .010]")); roda(JAQUETA, "def na_jaqueta", "borda ="); BJ = bvh("Corpo", "jaqueta"); C.tr = so_tronco("Corpo", "jaqueta")
    for l in "lr":
        molda("ombreira", "upperarm_", l, -.20, .44, -20, 200, .017, [jaq, lin], .013, (.7, 1.2, 1.4, 1.5, 1.4, 1.2, 1.), {"upperarm_" + l: .75, "clavicle_" + l: .25}, BJ); molda("coxa_p", "thigh_", l, .16, .72, 10, 170, .013, [jaq, jae]); molda("joelho_p", "calf_", l, -.08, .16, -65, 65, .020, [jaq, jae]); molda("canela_p", "calf_", l, .24, .74, -85, 85, .014, [jaq, jae])
        molda("antebraco", "lowerarm_", l, .20, .92, -180, 180, .009, [jae, lin], .009, (.7, 1., 1.2, 1.2, 1., .8)); molda("antebraco_p", "lowerarm_", l, .28, .84, 20, 160, .020, [jaq, jae])
    peca("peitoral", placa(np.array([[tronco(g_, z, .010 + .009 * math.sin(math.pi * v)) for g_ in np.linspace(-162, -18, 23)] for v, z in ((0, 1.50), (.35, 1.44), (.7, 1.37), (1, 1.31))]), .011, 0, 1, 1), [jaq, jae], PT, True); peca("barra_f", fora_de(cinta_(1.255, 1.318, .012, 4), V(0, -.03, 1.28), .009, 0, 0, 1), [jae, jae], PT, True)
    peca("nucleo", tubo([tronco(g_, z, .030) for g_, z in ((-90, 1.47), (-90, 1.42), (-79, 1.395), (-101, 1.365), (-90, 1.335))], [.0078], 6), dob, PT)
if SK == "pescador":      # peito nu, lenço de ponta, correia cruzada, calça larga dobrada no joelho e corda no quadril
    def na_c(P, o): o = o.astype(str); return (np.isin(o, ["pelvis", "thigh_l", "thigh_r", "spine_01"]) & (P[:, 2] < 1.045)) | (np.char.startswith(o, "calf") & (P[:, 2] > .36))
    casca("calca", "Corpo", na_c, lambda P: .013 + .026 * suave(.90, .50, P[:, 2]), cal, apara=16); alisa("calca", lambda P: np.ones(len(P)), 8, .5)
    for l in "lr": molda("dobra_c", "calf_", l, .08, .28, -180, 180, .007, [cal2, cal2], .010, (.6, 1.5, 1.8, 1.5, .6), None, bvh("calca")); fr, la, pa = eixos_mao(l); a_ = h("hand_" + l); peca("munh" + l, [torno(a_ + fr * z, fr, [(-.009, .034), (-.006, .040), (.006, .040), (.009, .034)], 10, la) for z in (-.030, -.012, .006)], cor, {"lowerarm_" + l: .6, "hand_" + l: .4}, True)
    peca("corda_q", fora_de(cinta_(.995, 1.042, .024, 5), V(0, -.03, 1.01), .014), jaq, CIN, True); peca("bico", placa(np.array([[tronco(-90 + g_ * (1 - v), 1.572 - .137 * v, .015) for g_ in np.linspace(-62, 62, 13)] for v in np.linspace(0, .97, 6)]), .009), jaq, PT, True)
    for n_, X in (("correia_f", [na_frente(x, z, 1, .007) for x, z in zip(np.linspace(-.145, .125, 12), np.linspace(1.475, 1.075, 12))]), ("correia_t", [na_frente(x, z, -1, .007) for x, z in zip(np.linspace(-.145, .125, 12), np.linspace(1.480, 1.075, 12))])): peca(n_, tubo(X, [.019], 8, .55), jaf, PT, True)
    peca("argola", torno(na_frente(-.012, 1.280, 1, .020), V(0, 1, 0), [(-.005, .017), (.005, .017), (.005, .029), (-.005, .029)], 14), con, PT, True)
    for k in range(4): peca("rolo%d" % k, torno(tronco(-172, 1.02, .034) + V(0, 0, -.070), V(1, .06 * (k - 1.5), 0), [(-.007 + .011 * (k - 1.5), .046), (.007 + .011 * (k - 1.5), .046), (.007 + .011 * (k - 1.5), .068 + .004 * (k % 2)), (-.007 + .011 * (k - 1.5), .068 + .004 * (k % 2))], 18), cor, {"pelvis": .7, "thigh_r": .3}, True)
    p = tronco(100, 1.535, .02); fios("pontas_l", [(cubica(p, p + V(k * .02, .05, .01), p + V(k * .05, .07, -.06), p + V(k * .06, .06, -c), 10), [.010, .022, .026, .008], 6, .22, V(1, 0, .2 * k)) for k, c in ((1, .17), (-1, .13))], jaq, osso="spine_03", linhas=5, prende=(1, .15, .03, .01, .006), vento=1., peso=.8, dobra=.2, bate=("tronco",))
if SK == "manto":      # túnica de um ombro só, colar largo de ouro, pano solto no ombro e saia cruzada, aberta na frente
    XZ = lambda x: 1.500 - 2.1 * x      # o decote cruza o peito
    def na_f(P, o): o = o.astype(str); return np.isin(o, ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "neck_01", "pelvis"]) & (P[:, 2] > 1.00) & (P[:, 2] < 1.575) & (P[:, 2] < XZ(P[:, 0])) & (np.abs(P[:, 0]) < .20)
    casca("faixa_m", "Corpo", na_f, lambda P: .012 + .016 * np.exp(-((P[:, 2] - 1.20) / .085) ** 2), jaq, apara=16); alisa("faixa_m", lambda P: np.ones(len(P)), 26, .5); BT_ = bvh("Corpo", "faixa_m")
    for s, n_ in ((1, "f"), (-1, "t")): debrum("debrum_" + n_, [na_frente(x, XZ(x) - .004, s, .006, BT_) for x in np.linspace(-.030, .145, 14)], .0095, lin)
    BO = bvh("Corpo", "faixa_m", "pescoco"); GO = []      # o colar largo assenta nos ombros: cada anel cai de cima até a pele
    for q_ in np.linspace(0, 1, 10):
        ln = []
        for az in AN: a = math.radians(az); x, y = math.sin(a) * (.078 + .072 * q_), -.036 - math.cos(a) * (.072 + .046 * q_); r = BO.ray_cast(Vector((x, y, 1.72)), Vector((0, 0, -1))); ln.append(V(x, y, r[0].z if r[0] is not None and r[0].z > 1.38 else 1.40))
        GO.append(ln)
    GO = macio(np.array(GO), 5, 5); GO[:, :, 2] += .016; [peca("colar%d" % k, placa(GO[a_:b_ + 1] + [0, 0, .004 * (k % 2 == 0)], .009), m_, PT, True) for k, (a_, b_, m_) in enumerate(((0, 2, lin), (2, 4, jaf), (4, 6, lin), (6, 7, jaf), (7, 9, lin)))]
    NC2, NL2 = 24, 8; CX = lambda q: I(q, [0, 1], [.190, .300]); CYr = lambda q: I(q, [0, 1], [.165, .285])
    G = [[elipse(-90 + 360 * i / NC2, 1.040 - .480 * q, CX(q) * (1 + .05 * q * math.sin(i * math.pi / 2)), CYr(q) * (1 + .05 * q * math.sin(i * math.pi / 2)), -.030) for i in range(NC2 + 1)] for q in np.linspace(0, 1, NL2)]
    def coxas(topo, base_, forca):
        def f(p): k = float(1 - suave(base_, topo, p[2])) * forca; s = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
        return f
    pano("saia", G, "pelvis", coxas(1.03, .70, .60), [1, .35, .06, .015, .006, .003, .002, .002], folga=.030, vento=.55, bate=("tronco", "pernas"), peso=2.6, dobra=.12, dentro=.25, inercia=.18)
    veste("saia", "saia", np.tile(np.linspace(0, NC2, 89), (36, 1)), np.tile(np.linspace(0, NL2 - 1, 36)[:, None], (1, 89)), .009, [jaq, jaf, jae], 0, 1, 2, pinta_=lambda u, q: 2 if q > NL2 - 1.75 or 2.0 < q < 2.36 or 3.9 < q < 4.26 or u < .5 or u > NC2 - .5 else 0); peca("cinto_o", fora_de(cinta_(1.018, 1.062, .020, 4), V(0, -.03, 1.04), .012), lin, CIN, True)
    NL, NC = 9, 9; OMB = lambda p: {"spine_03": .72, "clavicle_l": .28 * float(suave(-.12, .12, p[0])), "clavicle_r": .28 * float(1 - suave(-.12, .12, p[0]))}
    G = [[elipse(g_, 1.500 - .62 * q, I(q, [0, .20, 1], [.180, .225, .30]), I(q, [0, .20, 1], [.105, .150, .25]), -.010) for g_ in np.linspace(78, 176, NC)] for q in np.linspace(0, 1, NL)]
    pano("capa", G, "spine_03", OMB, [1, .8, .10, .02, .01, 0, 0, 0, 0], folga=.028, vento=.45, bate=("tronco", "pernas", "bracos"), peso=2.6, dobra=.12, dentro=.3, inercia=.14)
    veste("capa", "capa", np.tile(np.linspace(0, NC - 1, 41), (33, 1)), np.tile(np.linspace(0, NL - 1, 33)[:, None], (1, 41)), .010, [jaq, jaq, jae], 0, 1, 2, pinta_=lambda u, q: 2 if q > NL - 1.6 or u < .45 or u > NC - 1.45 else 0); a_ = tronco(150, 1.505, .030); peca("broche", [(*bola(a_, (.026, .026, .026), 10, 8), 0), (*bola(a_ + V(-.012, .010, .008), (.014, .014, .014), 8, 6), 1)], [lin, dob], "spine_03", True)
    for l in "lr": molda("bracel", "upperarm_", l, .42, .60, -180, 180, .007, [lin, jae], .008, (.8, 1.2, 1.2, .8), None, BC)
if SK == "gelo":      # casaco comprido, com pele na gola, no punho e na barra; luva de couro
    troca(JAQUETA, ("[.092, .076, .058, .050]", "[.012, .010, .008, .006]"), ("L * .74", "L * 1.02"), ("np.full(len(P), .0125)", ".017 + .020 * np.exp(-((P[:, 2] - 1.20) / .10) ** 2)"), ('np.ones(len(P)), 5, .4', 'np.ones(len(P)), 24, .5'), ('["spine_02", "spine_03"', '["spine_01", "spine_02", "spine_03"'), ("(P[:, 2] > 1.312)", "(P[:, 2] > 1.085)")); roda(JAQUETA, "def na_jaqueta", "for s, l in"); C.tr = so_tronco("Corpo", "jaqueta"); BJ = bvh("Corpo", "jaqueta")
    for l in "lr": molda("manga", "lowerarm_", l, -.05, .72, -180, 180, .015, [jaq, jaq], .010, (1.1, 1.1, 1.1, 1, 1, 1, 1), None, BC); G_, c_ = membro(BC, "lowerarm_" + l, .76, .76, -180, 170, .020, 17, 1); peca("pele_p" + l, tufo(G_[0], .021), pel_, "lowerarm_" + l, True)
    debrum("vista_g", [na_frente(0, z, 1, .008, BJ) for z in np.linspace(1.10, 1.54, 12)], .013, pel_); peca("pele_g", tufo(gola(.42, .43, .022, 1)[0][:-1], .025), pel_, {"spine_03": .7, "neck_01": .3}, True)
    NC2, NL2 = 24, 8; CX = lambda q: I(q, [0, 1], [.195, .310]); CYr = lambda q: I(q, [0, 1], [.170, .290])
    G = [[elipse(-90 + 360 * i / NC2, 1.085 - .500 * q, CX(q) * (1 + .04 * q * math.sin(i * math.pi / 2)), CYr(q) * (1 + .04 * q * math.sin(i * math.pi / 2)), -.030) for i in range(NC2 + 1)] for q in np.linspace(0, 1, NL2)]
    def coxas(topo, base_, forca):
        def f(p): k = float(1 - suave(base_, topo, p[2])) * forca; s = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
        return f
    pano("casaco", G, "pelvis", coxas(1.05, .70, .60), [1, .40, .07, .015, .006, .003, .002, .002], folga=.030, vento=.5, bate=("tronco", "pernas"), peso=2.8, dobra=.14, dentro=.25, inercia=.18)
    veste("casaco", "casaco", np.tile(np.linspace(0, NC2, 89), (36, 1)), np.tile(np.linspace(0, NL2 - 1, 36)[:, None], (1, 89)), .012, [jaq, jae, pel_, lin], 0, 1, 2, pinta_=lambda u, q: 2 if q > NL2 - 1.75 or u < .7 or u > NC2 - .7 else 3 if NL2 - 2.35 < q < NL2 - 2.05 else 0); peca("cinto_g", fora_de(cinta_(1.068, 1.115, .022, 4), V(0, -.03, 1.09), .012), cou, CIN, True)
# ---------------------------------------------------------------- lança
x_ = T[LANCA]; i0, i1 = x_.index("CABO, PONTA"), x_.index('peca("lanca"'); exec(compile(x_[:i0], "pegada", "exec"), g); CABO, PONTA = -.60, 1.02      # q(x, a, b): ponto ao longo da haste, para o lado e para fora
def lamina(xs, w, e, k): return tira([(x, 0) for x in xs], w, e, k)
def tira(p, w, e, k):
    """lâmina de quatro quinas que segue os pontos p (ao longo, lado), com meia largura w e meia espessura e"""
    e = np.broadcast_to(e, len(p)); VV = []; [VV.extend([q(x, a_ + w_), q(x, a_, e_), q(x, a_ - w_), q(x, a_, -e_)]) for (x, a_), w_, e_ in zip(p, w, e)]
    return np.array(VV), [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(len(p) - 1) for j in range(4)] + [(3, 2, 1, 0), tuple(len(VV) - 4 + j for j in range(4))], k
anel = lambda x, r, s, k: (*torno(q(x), d, [(-s, r - .007), (-s * .7, r), (s * .7, r), (s, r - .007)], 9), k); MD, LI, FA, LA_, DO, JA = range(6)
pt = [(*tubo([q(x) for x in np.linspace(CABO, .72, 12)], [.0165, .0175, .0175, .0165], 9), MD), anel(CABO, .024, .018, LI)]
if SK == "futurista":      # dois dentes e, no vão, a lâmina de energia
    pt += [anel(x, .024, .05, JA) for x in (-.45, -.25, .22, .50)] + [anel(x, .021, .010, DO) for x in (-.32, .34, .60)] + [anel(.70, .030, .035, JA)]
    pt += [tira([(.70, s * .015), (.76, s * .050), (.84, s * .052), (.93, s * .040), (1.0, s * .026)], [.012, .016, .015, .012, .002], .012, LA_) for s in (1, -1)] + [lamina([.75, .80, .90, .98, 1.04], [.004, .020, .020, .012, .001], [.004, .006, .006, .005, .001], DO)]
if SK == "manto":      # folha larga de ouro com guarda em volutas
    pt += [anel(x, .0215, .010, LI) for x in np.linspace(-.5, .60, 9)] + [(*bola(q(.715), (.030, .030, .030), 10, 8), LA_), lamina([.735, .77, .82, .88, .95, 1.03], [.016, .040, .070, .064, .038, .001], [.010, .014, .014, .013, .010, .001], LA_), lamina([.79, .83, .88, .95], [.004, .022, .020, .003], [.016, .0175, .0165, .012], DO)]
    pt += [tira([(.735, s * .018), (.725, s * .060), (.755, s * .090), (.805, s * .098)], [.016, .014, .011, .001], .009, LA_) for s in (1, -1)]
if SK == "pescador":      # arpão: haste de ferro com farpas e a corda amarrada
    pt += [anel(x, .0235, .009, FA) for x in (*np.arange(.38, .66, .017), *np.arange(-.30, -.16, .017))] + [(*tubo([q(.70), q(.80), q(.93)], [.015, .012, .010], 8), LA_), lamina([.90, .925, .96, 1.03], [.010, .034, .024, .001], [.010, .012, .009, .001], LA_)]
    pt += [tira([(x, s * .010), (x - .035, s * .034), (x - .075, s * .052)], [.012, .010, .001], .008, LA_) for s, x in ((1, .93), (-1, .93), (1, .86))] + [(*tubo(cubica(q(.44, .02), q(.34, .065), q(.12, .070), q(-.17, .022), 14), [.0075], 6), FA)]
if SK == "gelo":      # cristal que cresceu na ponta, com lascas
    pt += [anel(x, .024, .022, FA) for x in (-.5, -.1, .14, .28, .62)] + [anel(.69, .036, .030, FA), lamina([.70, .76, .84, .90, .96, 1.05], [.016, .042, .032, .036, .021, .001], [.014, .024, .019, .019, .012, .001], LA_)]
    pt += [tira([(.72, s * .012), ((.72 + x1) / 2, s * a1 * .55), (x1, s * a1)], [.020, .015, .001], .013, LA_) for s, x1, a1 in ((1, .87, .085), (-1, .83, .070), (1, .79, .062))]
# a mão de trás descansa no quadril: se a saia ou o casaco batesse nela, enroscava na coxa a cada recuo
exec(compile(x_[i1:].replace("M.cfg.update({", 'M.cfg.update({"solta_do_braco": ["saia", "casaco"], "solta_da_mao": ["saia", "casaco"], '), "fecha", "exec"), g)
