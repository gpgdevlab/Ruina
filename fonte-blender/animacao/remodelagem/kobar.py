"""KOBAR, o que dobra o caminho. Traje justo escuro com a linha dobrada, jaqueta curta aberta, antebraços e canelas enfaixados, dreads
presos por uma faixa e uma lança que corta o espaço. Corpo do Thor, mais magro.
uso: python kobar.py <thor.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
ent, sai = sys.argv[1:3]; ESC = 1.20; abre(ent, "kobar"); rg = np.random.default_rng(12)
tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Corpo", "cabeca", "orelha-1", "orelha1", "botal", "botar")], exceto=("Corpo", "cabeca", "orelha-1", "orelha1", "botal", "botar"))
OMBRO = .026      # o corpo é emprestado de um lutador pesado: ombro mais perto do centro, músculo alisado e tudo mais fino
bpy.context.view_layer.objects.active = M.arm; M.arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
for b in M.arm.data.edit_bones:
    if b.name[:-2] in ("upperarm", "lowerarm", "hand") or b.name.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb"): b.use_connect = False
def filhos(b): return [b] + [y for x in b.children for y in filhos(x)]
for l, s_ in (("l", 1), ("r", -1)):
    cl = M.arm.data.edit_bones["clavicle_" + l]; q_ = [b for b in filhos(cl) if b != cl]; X_ = [(b, b.head.copy(), b.tail.copy()) for b in q_]
    for b, a_, c_ in X_: b.head = a_ - Vector((s_ * OMBRO, 0, 0)); b.tail = c_ - Vector((s_ * OMBRO, 0, 0))
bpy.ops.object.mode_set(mode="OBJECT")
o = D["Corpo"]; nm, W = matriz_pesos(o); P = pts(o); dl = np.array([1. if g.endswith(("_l", "_r")) and g.split("_")[0] in ("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb") else .5 if g.startswith("clavicle") else 0. for g in nm]); P[:, 0] -= np.sign(P[:, 0]) * OMBRO * (W @ dl); o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()
do_ = np.array(nm)[W.argmax(1)]; alisa("Corpo", lambda P: np.array([1. if x[:5] == "spine" or x[:4] == "clav" or x == "pelvis" else .8 if x[:5] in ("upper", "thigh") else .0 for x in do_]), 26, .5)
for n in ("Corpo", "botal", "botar"): afina(n, {"upperarm": .68, "lowerarm": .76, "spine_03": .84, "spine_02": .84, "spine_01": .84, "pelvis": .88, "thigh": .82, "calf": .86, "clavicle": .84})
pele = mat("pele", (.30, .17, .11)); boc = mat("boca", (.34, .17, .14)); bar = mat("barba", (.10, .06, .05)); cab = mat("cabelo", (.030, .022, .026)); cac = mat("cabelo_c", (.062, .042, .038)); pon = mat("ponta", (.16, .10, .07)); con = mat("conta", (.80, .60, .28))
tra = mat("traje", (.06, .07, .13)); pai_ = mat("painel", (.12, .14, .24)); lin = mat("linha", (.70, .62, .50)); jaq = mat("jaqueta", (.72, .42, .12)); jae = mat("jaqueta_e", (.40, .20, .07)); jaf = mat("forro", (.10, .22, .24)); fai = mat("faixa", (.66, .58, .46)); cou = mat("couro", (.17, .11, .08)); sol = mat("sola", (.60, .55, .46))
bra = mat("olho", (.95, .95, .94)); iri = mat("iris", (.22, .12, .06)); esc = mat("escuro", (.03, .02, .02)); sbr = mat("sobrancelha", (.07, .045, .04)); mad = mat("madeira", (.22, .12, .08)); lam = mat("lamina", (.20, .26, .34)); dob = mat("dobra", (.45, 1., .85), 3.)
W_ = matriz_pesos(D["Corpo"]); apaga("Corpo", np.isin(np.array(W_[0])[W_[1].argmax(1)], ["foot_l", "foot_r", "ball_l", "ball_r"]) & (pts(D["Corpo"])[:, 2] < .16))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 0 if c[2] > 1.60 else 1
    if d[:4] in MAO: return 0
    if d[:5] == "spine" and abs(c[0]) > .105 and c[2] < 1.36: return 2      # painel do flanco
    return 1
pinta("Corpo", [pele, tra, pai_], cor_corpo)
for n in ("cabeca", "orelha-1", "orelha1"): D[n].data.materials.clear(); D[n].data.materials.append(pele)
for n in ("Corpo", "cabeca", "orelha-1", "orelha1"): D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons))
# ---------------------------------------------------------------- rosto: nariz largo, lábios cheios, maçã do rosto alta, queixo firme
o = D["cabeca"]; P = pts(o); fr_ = P[:, 1] < -.10
bx = suave(1.715, 1.655, P[:, 2]); P[:, 0] *= 1 - .10 * bx; pe_ = suave(1.665, 1.635, P[:, 2]) * suave(-.115, -.085, P[:, 1]); P[:, 0] *= 1 - .12 * pe_; P[:, 1] = -.030 + (P[:, 1] + .030) * (1 - .14 * pe_); ba_ = suave(1.640, 1.622, P[:, 2]); P[:, :2] = [0, -.03] + (P[:, :2] - [0, -.03]) * (1 - .12 * ba_)[:, None]
nz = np.exp(-((P[:, 2] - 1.713) / .015) ** 2) * suave(-.150, -.172, P[:, 1]) * (np.abs(P[:, 0]) < .036); P[:, 0] *= 1 + .42 * nz
P[:, 1] += .55 * np.maximum(0, -.186 - P[:, 1]) * np.exp(-((P[:, 2] - 1.708) / .022) ** 2); la_ = np.exp(-((P[:, 2] - 1.6785) / .0105) ** 2) * suave(-.125, -.150, P[:, 1]) * np.exp(-(P[:, 0] / .030) ** 2); P[:, 1] -= .0052 * la_
ma = np.exp(-((P[:, 2] - 1.722) / .016) ** 2) * suave(.035, .055, np.abs(P[:, 0])) * suave(-.06, -.10, P[:, 1]); P[:, 0] *= 1 + .05 * ma
qx = suave(1.650, 1.622, P[:, 2]) * suave(-.09, -.13, P[:, 1]); P[:, 0] *= 1 - .08 * qx
o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()
apaga("cabeca", pts(D["cabeca"])[:, 2] < 1.617); R = Rosto("cabeca", eixo_y=-.070, z_olho=1.7425); am = lambda u: math.sin(math.pi * min(1, max(0, u)) ** .8) ** .7
R.remendo("olho_", 11, 46, lambda u: .0098 * am(u) + .0025 * u, lambda u: -.0098 * am(u) + .002 * u, .0022, bra)
R.remendo("iris_", 18, 34, lambda u: .0092, lambda u: -.0092 * math.sin(math.pi * (.18 + .64 * u)) ** .5, .0040, iri, 7)
R.remendo("cilio_", 9, 52, lambda u: .0138 * am(.15 + .75 * u) + .003 * u, lambda u: .0098 * am(.15 + .75 * u) + .003 * u, .0056, esc)
R.remendo("sobrancelha_", 5, 58, lambda u: I(u, [0, .25, .65, 1], [.0255, .0330, .0395, .0290]), lambda u: I(u, [0, .25, .65, 1], [.0135, .0185, .0265, .0240]), .0090, sbr, 11)
me = D["cabeca"].data; me.materials.append(boc); me.materials.append(esc); P = pts(D["cabeca"]); idx = np.array([p_.material_index for p_ in me.polygons]); ce = np.array([P[list(p_.vertices)].mean(0) for p_ in me.polygons]); u_ = np.abs(ce[:, 0]) / .0265; zb = ce[:, 2] - 1.6785; f0 = (ce[:, 1] < -.13) & (u_ < 1)
idx[f0 & (zb < .0080 * (1 - u_ ** 1.6)) & (zb > -.0098 * (1 - u_ ** 2.2))] = 1; idx[f0 & (np.abs(zb + .0010 * (1 - u_)) < .0011)] = 2; me.polygons.foreach_set("material_index", idx.astype(np.int32)); me.update()
def rosto_barba(P, o):
    """linha do maxilar, cavanhaque e bigode, aparados curtos"""
    az = np.degrees(np.arctan2(np.abs(P[:, 0]), -(P[:, 1] + .070))); z = P[:, 2]
    maxilar = (z < I(az, [0, 22, 40, 70, 88, 100], [1.6655, 1.661, 1.659, 1.678, 1.712, 1.725])) & (az < 97) & (z > 1.612); big = (z > 1.690) & (z < 1.7025) & (az < 24); lado = (az > 20) & (az < 31) & (z < 1.698); return maxilar | big | lado
casca("barba", "cabeca", rosto_barba, .0036, bar, apara=6)
# ---------------------------------------------------------------- dreads: cada um é uma corda com nós, de grossura e comprimento próprios
CR_ = V(0, -.070, 1.765); B_ = bvh("cabeca")
def couro_cab(az, el):
    a, e = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); q = B_.ray_cast(Vector(CR_ + d * .4), Vector(-d)); return np.array(q[0]), d
LIN = ([0, 25, 45, 60, 72, 84, 100, 180], [43, 43, 40, 30, 12, -8, -10, -22]); G = []      # raiz do cabelo: testa, têmpora, orelha, nuca
for el in (90, 76, 62, 50, 40, 28, 14, 0, -12, -22):
    ln = []
    for az in range(-180, 181, 12): lim = I(abs(az), *LIN); p, d = couro_cab(az, max(el, lim)); ln.append(p + d * (.010 if el > lim else -.004))
    G.append(ln)
peca("cabelo_b", placa(np.array(G), .006), cab, "head", True)
def dread(P, r, tom, conta=None, ns=8, claro=1.1):
    """corda torcida: dois gomos dão a volta nela e o raio incha e aperta sem ritmo certo. tom: 0 escuro, 1 castanho; conta: onde fica o anel de metal;
    claro: a partir de onde a mecha é queimada de sol (a troca de cor é desfiada, não um corte reto)"""
    p = np.asarray(P, float); L_ = np.linalg.norm(np.diff(p, axis=0), axis=1).sum(); n = max(18, int(L_ / .0062)); u = np.linspace(0, 1, n); f0, f1 = rg.uniform(0, 6.28, 2); q = u * L_
    rr = r * (1 + .10 * np.sin(q * 95 + f0) + .07 * np.sin(q * 171 + f1)) * I(u, [0, .08, .50, .86, .96, 1], [.78, 1, .98, .80, .60, .22])
    Q = np.stack([I(u, np.linspace(0, 1, len(p)), p[:, i]) for i in range(3)], 1); X, F = tubo(Q, rr, ns, 1.); a = np.tile(np.arange(ns) * 2 * math.pi / ns, n); g = np.repeat(q, ns); X = np.asarray(X, float); c = np.repeat(Q, ns, 0)
    if len(X) == len(c): X = c + (X - c) * (1 + .15 * np.sin(2 * a + g * 150 + f0))[:, None]
    if conta:
        z_ = (np.abs(np.repeat(u, ns) - conta) * L_ < .0070); X[z_] = c[z_] + (X[z_] - c[z_]) / (np.linalg.norm(X[z_] - c[z_], axis=1, keepdims=True) + 1e-9) * r * 1.02
    m = []
    for f in F: k = np.mean([v // ns for v in f]) / (n - 1); d = (f[0] % ns); m.append(3 if conta and abs(k - conta) * L_ < .0085 else 2 if k > claro + .07 * math.sin(d * 2.4 + f0) else 1 if tom or k > claro - .16 + .08 * math.sin(d * 1.9 + f1) else 0)
    return dict(p=p, V=X, F=F, u=np.repeat(u, ns), m=m)
def queda(az, el, comp, fora, az2=None, solta=0.):
    """da raiz para fora, faz a curva por cima dos de baixo e cai. fora: quanto o dread se afasta da cabeça; az2: para que lado ele termina"""
    a, d = couro_cab(az, el); f = math.radians(az if az2 is None else az2); h_ = V(math.sin(f), -math.cos(f), 0); r0 = .092 + fora; cx = V(0, -.062, 0)
    b = a + d * (.030 + fora * .55) + V(0, 0, .012); c = cx + h_ * r0 * V(.94, 1.04, 0) + V(0, 0, a[2] - comp * .30 + .010); e = cx + h_ * (r0 + solta) * V(.94, 1.04, 0) + V(0, 0, a[2] - comp); return cubica(a - d * .006, b, c, e, 12)
H = []; j = 0
for el, n, comp, fora, r in ((-10, 11, .170, .014, .0118), (4, 15, .200, .024, .0125), (17, 16, .232, .036, .0128), (30, 16, .258, .048, .0132), (44, 14, .280, .060, .0134), (58, 11, .295, .071, .0134), (74, 7, .305, .080, .0130)):
    for i in range(n):
        az = -180 + 360 * (i + .5 * (j % 2) + rg.uniform(-.18, .18)) / n; az = (az + 180) % 360 - 180; ab = abs(az)
        if el < I(ab, *LIN) + 3: continue
        s = 1 if az > 0 else -1; fim = max(ab, 70 + 14 * rg.random()) if el < 70 else max(ab, 80)      # os da frente abrem para o lado e emolduram o rosto, sem passar por cima dele
        c = comp * rg.uniform(.72, 1.14) * (.84 if fim < 88 else 1.); H.append(dread(queda(az, el, c, fora * rg.uniform(.76, 1.2), s * min(180, fim), rg.uniform(-.012, .034)), r * rg.uniform(.78, 1.22), int(rg.random() < .36), rg.uniform(.55, .80) if rg.random() < .15 else None, claro=rg.uniform(.80, .93) if rg.random() < .45 else 1.3))
    j += 1
for az, el, x, y, z in ((-24, 60, -.070, .060, .090), (18, 66, .062, .045, .100), (-60, 64, -.105, .085, .055), (40, 72, .050, .110, .092), (-150, 66, -.040, .150, .065), (160, 60, .050, .150, .050), (-100, 70, -.120, .110, .040), (70, 62, .110, .080, .050), (0, 78, -.020, .120, .095)):      # os do alto, que sobem antes de cair e quebram a silhueta redonda
    a, d = couro_cab(az, el); H.append(dread(cubica(a - d * .006, a + d * .050 + V(0, 0, .018), a + V(x * .9, y * .8, z * .70), a + V(x * 1.15, y * 1.25, -.055 - .5 * abs(x)), 12), .0128 * rg.uniform(.9, 1.15), int(rg.random() < .5), claro=rg.uniform(.82, .92)))
print("DREADS", len(H)); fios("dreads", H, [cab, cac, pon, con], linhas=5, prende=(1, .30, .085, .040, .026), bola_=(V(0, -.072, 1.752), .098), vento=.55, peso=1.25, dobra=.45, rosto=True)
# faixa na testa, com o nó e duas pontas soltas atrás
ZF = lambda az: 1.788 + .022 * math.cos(math.radians(az)); an = np.linspace(-180, 180, 37)
def testa(az, z, e): a = math.radians(az); d = V(math.sin(a), -math.cos(a), 0); q = B_.ray_cast(Vector(V(0, -.070, z) + d * .4), Vector(-d)); return np.array(q[0]) + d * e
peca("faixa_t", fora_de(np.array([[testa(az, ZF(az) + dz, .0125 + .003 * (abs(dz) < .01)) for az in an] for dz in (.019, .007, -.007, -.019)]), CR_, .007, 0, 0, 1), [jaq, jae], "head", True)
peca("faixa_f", fora_de(np.array([[testa(az, ZF(az) + dz, .0205) for az in an] for dz in (.0035, -.0035)]), CR_, .004), lin, "head", True)
p, d = couro_cab(180, 6); peca("no_t", [bola(p + d * .020, (.020, .016, .017), 10, 7)], jaq, "head", True)
fios("pontas_t", [(cubica(p + d * .022, p + d * .060 + V(s * .015, 0, .010), p + d * .085 + V(s * .035, 0, -.07), p + d * .070 + V(s * .045, 0, -c), 10), [.006, .013, .015, .013], 6, .50, V(1, 0, .2 * s)) for s, c in ((1, .175), (-1, .215))], jaq, linhas=5, prende=(1, .12, .02, .008, .004), vento=1.2, peso=.8, dobra=.2, bola_=(V(0, -.072, 1.752), .100), cabelo="fita")
# ---------------------------------------------------------------- traje: gola alta e a linha que dobra em quina, do peito até a canela
C.corpo = bvh("Corpo"); C.tr = so_tronco("Corpo"); PT = pele_de("Corpo"); BC = C.corpo
BN = [bvh("cabeca"), bvh("Corpo")]
def pesc(az, z, e):
    a = math.radians(az); d = V(math.sin(a), -math.cos(a), 0); c = V(0, -.030, z); r = 0
    for b in BN:
        x = c + d * .001; q_ = b.ray_cast(Vector(c + d * .16), Vector(-d))
        if q_[0] is not None: r = max(r, float((np.array(q_[0]) - c) @ d))
    return c + d * (min(r, .098) + e)
AG = np.linspace(-180, 180, 33); GG = np.array([[pesc(az, z - .012 * math.cos(math.radians(az)) * (z > 1.58), e) for az in AG] for z, e in ((1.626, .009), (1.616, .014), (1.585, .014), (1.560, .014), (1.540, .010))])
GG = np.array([np.stack([np.convolve(np.r_[r[-3:-1, i], r[:, i], r[1:3, i]], np.ones(5) / 5, "valid") for i in range(3)], 1) for r in GG]); peca("gola_t", fora_de(GG, V(0, -.03, 1.58), .010, 0, 0, 1), [tra, lin], {"neck_01": .6, "spine_03": .4}, True)
peca("linha_p", [tubo([tronco(g_, z, .003) for g_, z in ((-90, 1.50), (-90, 1.40), (-74, 1.352), (-104, 1.292), (-90, 1.245), (-90, 1.12), (-112, 1.07), (-138, 1.04))], [.0075], 5, .6)], lin, PT)
peca("linha_l", [tubo([tronco(g_, z, .003) for g_, z in ((-124, 1.30), (-142, 1.24), (-124, 1.18), (-146, 1.11), (-150, 1.05))], [.0062], 5, .6), tubo([tronco(g_, z, .003) for g_, z in ((-56, 1.30), (-38, 1.24), (-56, 1.18), (-34, 1.11), (-30, 1.05))], [.0062], 5, .6)], lin, PT)
def na_perna(osso, L_, e=.004): return [membro(BC, osso, s, s + .001, g_, g_ + 1, e, 2, 2)[0][0, 0] for s, g_ in L_]
for l in "lr":
    peca("linha_c" + l, tubo(na_perna("thigh_" + l, ((.06, 82), (.30, 82), (.42, 50), (.54, 96), (.66, 70), (.92, 70))), [.0080], 5, .6), lin, "thigh_" + l)
    peca("linha_j" + l, tubo(na_perna("calf_" + l, ((.04, 66), (.18, 66), (.28, 40), (.38, 62))), [.0075], 5, .6), lin, "calf_" + l)
    G_, c_ = membro(BC, "calf_" + l, -.09, .13, -60, 60, .010, 11, 6, perfil=[.5, 1.2, 1.5, 1.5, 1.2, .6]); peca("joelho" + l, fora_de(G_, c_, .010, 0, 0, 1), [pai_, lin], {"calf_" + l: .55, "thigh_" + l: .45}, True)
# ---------------------------------------------------------------- cinto baixo com bolsa atrás
CIN = {"pelvis": .7, "spine_01": .3}; AN = np.linspace(-180, 180, 41); cinta_ = lambda z0, z1, e, n=4: np.array([[tronco(g_, z, e) for g_ in AN] for z in np.linspace(z1, z0, n)])
peca("cinto", fora_de(cinta_(.992, 1.034, .012), V(0, -.03, 1.01), .012), cou, CIN); p, l_, c_, o_ = base_local(-90, 1.013, .028); peca("fivela", caixa(p, (l_, c_, o_), (.034, .024, .009)), lin, CIN)
# ---------------------------------------------------------------- botas leves de cano enfaixado; antebraços enfaixados
for l in "lr":
    n = "bota" + l; D[n].data.materials.clear(); D[n].data.materials.append(cou); D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons)); b0 = h("ball_" + l) * [1, 1, 0]; f_ = un((t("ball_" + l) - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_)
    PB = pts(D[n]); PB = PB[PB[:, 2] < .05]; yb = (PB - b0) @ f_; y0b, y1b = yb.min(), yb.max(); q = lambda x, y, z: b0 + e_ * x + f_ * y + V(0, 0, z)
    for nome, oss, y0, y1, w0, w1 in (("sola_f", "ball_" + l, -.030, y1b + .004, .046, .038), ("sola_t", "foot_" + l, y0b - .004, -.022, .038, .046)):
        ys = np.linspace(y0, y1, 7); W = I(ys, [y0, (y0 + y1) / 2, y1], [w0 * .86, max(w0, w1), w1 * .72]); PP = [q(s * w, y, z) for z in (.006, -.034) for s, seq in ((1, zip(ys, W)), (-1, list(zip(ys, W))[::-1])) for y, w in seq]; m = 14
        peca(nome + l, (np.array(PP), [(i, (i + 1) % m, m + (i + 1) % m, m + i)[::-1] for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))[::-1]]), sol, oss)
    alisa(n, lambda P, l=l: suave(.10, .05, P[:, 2]) * suave(-.03, .02, (P - b0) @ f_), 40, .5); PB = pts(D[n]); PB = PB[(PB[:, 2] < .09) & ((PB - b0) @ f_ > -.02)]; lg = np.abs((PB - b0) @ e_).max(); cx_ = ((PB - b0) @ e_).max() + ((PB - b0) @ e_).min()
    peca("biqueira" + l, [(*bola(b0 + e_ * cx_ / 2 + f_ * (y1b * .36) + V(0, 0, .024), (lg * 1.04, y1b * .74, .043), 14, 9, (e_, f_, Z_)), 0)], cou, "ball_" + l, True)
    BT = bvh("Corpo", "bota" + l)
    for i, x in enumerate(np.arange(.44, .80, .062)): anel_perna("tira_b%d%s" % (i, l), "calf_" + l, x, x + .058, .010 + .003 * (i % 2), fai, BT)
    for i, x in enumerate(np.arange(.24, .94, .098)):      # volta em diagonal: um lado mais alto que o outro
        G_, c_ = membro(BC, "lowerarm_" + l, x, x + .090, -180, 180, .007 + .003 * (i % 2), 21, 3, perfil=[.8, 1.1, .8]); d_ = un(t("lowerarm_" + l) - h("lowerarm_" + l)); G_ = G_ + d_ * (.010 * np.cos(np.radians(np.linspace(-180, 180, 21)))[None, :, None] * (1 if i % 2 else -1)); peca("tira_a%d%s" % (i, l), fora_de(G_, c_, .007), fai, "lowerarm_" + l, True)
    fr, la, pa = eixos_mao(l); a_ = h("hand_" + l); peca("tira_m" + l, [torno(a_ + fr * z, fr, [(-.013, .034), (-.010, .042), (.010, .043), (.013, .034)], 12, la) for z in (.004, .030)], fai, "hand_" + l, True)
# ---------------------------------------------------------------- jaqueta curta aberta: ombro largo, manga até o cotovelo com punho virado, barra solta e capuz caído
def na_jaqueta(P, o):
    o = o.astype(str); tr = np.isin(o, ["spine_02", "spine_03", "clavicle_l", "clavicle_r", "neck_01"]); br = np.char.startswith(o, "upperarm"); r = np.zeros(len(P), bool)
    for l in "lr": a, c = h("upperarm_" + l), t("upperarm_" + l); L = np.linalg.norm(c - a); r |= (o == "upperarm_" + l) & ((P - a) @ ((c - a) / L) < L * .74)
    abre_ = (P[:, 1] < -.02) & (np.abs(P[:, 0]) < I(P[:, 2], [1.26, 1.40, 1.52, 1.58], [.092, .076, .058, .050])); return ((tr & (P[:, 2] > 1.312) & (P[:, 2] < 1.575)) | (br & r)) & ~abre_
def folga_j(P):
    e = np.full(len(P), .0125)
    for l in "lr": a, c = h("upperarm_" + l), t("upperarm_" + l); L = np.linalg.norm(c - a); e += .003 * suave(.35, .75, (P - a) @ ((c - a) / L) / L) * (np.abs(P[:, 0]) > .20)
    return e
casca("jaqueta", "Corpo", na_jaqueta, folga_j, jaq, apara=14); alisa("jaqueta", lambda P: np.ones(len(P)), 5, .4)
for s, l in ((1, "l"), (-1, "r")):
    a, c = h("upperarm_" + l), t("upperarm_" + l); L = np.linalg.norm(c - a); d = (c - a) / L; ref = np.cross(d, Z_); BJ = bvh("Corpo", "jaqueta"); G_, c_ = membro(BJ, "upperarm_" + l, .68, .765, -180, 180, .0055, 25, 4, perfil=[.7, 1., 1., .7]); peca("punho_j" + l, fora_de(G_, c_, .008), jae, "upperarm_" + l, True)
    G_, c_ = membro(BJ, "upperarm_" + l, .57, .61, -180, 180, .003, 25, 3); peca("fita_j" + l, fora_de(G_, c_, .006), lin, "upperarm_" + l, True)
BJ = bvh("Corpo", "jaqueta"); C.tr = so_tronco("Corpo", "jaqueta")
borda = [(s, z) for z in np.linspace(1.30, 1.545, 9) for s in (1,)]
for s in (1, -1):      # vista da frente: debrum escuro que segue a abertura até a gola
    X = [V(s * I(z, [1.26, 1.40, 1.52, 1.58], [.092, .076, .058, .050]), 0, z) for z in np.linspace(1.290, 1.560, 10)]; X = [np.array(BJ.ray_cast(Vector((x[0] * 1.06, -.5, x[2])), Vector((0, 1, 0)))[0]) + V(0, -.006, 0) for x in X]; peca("vista%d" % s, tubo(X, [.008, .009, .009], 6, .55), jae, PT)
# capuz caído nas costas e gola em volta do pescoço
BJ = bvh("Corpo", "jaqueta"); UC = np.linspace(-150, 150, 31)
def ombro(az, r, e):
    """ponto em cima dos ombros, a r do pescoço"""
    a = math.radians(az); x, y = math.sin(a) * r, -.030 + math.cos(a) * r * .92; q_ = BJ.ray_cast(Vector((x, y, 1.75)), Vector((0, 0, -1))); return V(x, y, (q_[0].z if q_[0] is not None else 1.46) + e)
G = []
for r, e in ((.086, .034), (.096, .052), (.112, .050), (.126, .026), (.130, .002)): G.append([ombro(az, r * (1 + .10 * math.cos(math.radians(az)) ** 2 * (abs(az) < 90)), 0) * V(1, 1, 0) + V(0, 0, max(min(ombro(az, r, e)[2], 1.625), 1.47)) for az in UC])
G = np.array(G); K5 = np.ones(5) / 5; G = np.array([np.stack([np.convolve(np.r_[[r[0, i]] * 2, r[:, i], [r[-1, i]] * 2], K5, "valid") for i in range(3)], 1) for r in G]); peca("capuz", placa(G[:, ::-1], .012, 0, 1, 0), [jaq, jaf], {"spine_03": .85, "neck_01": .15}, True)
def costas(x, z, e): q_ = BJ.ray_cast(Vector((x, .6, z)), Vector((0, -1, 0))); return V(x, (q_[0].y if q_[0] is not None else .08) + e, z)
G = [[costas(w * u_, z - dz * (1 - u_ * u_), e * (1 - .55 * u_ * u_)) for u_ in np.linspace(-1, 1, 13)] for w, z, dz, e in ((.112, 1.530, .0, .046), (.120, 1.510, .012, .056), (.108, 1.475, .024, .054), (.080, 1.440, .030, .040), (.040, 1.405, .024, .020))]
peca("capuz_b", placa(np.array(G)[:, ::-1], .014, 0, 1, 0), [jaf, jaq], "spine_03", True)
# barra da jaqueta: pano solto, preso no peito
def TR_(p): k = float(suave(1.20, 1.36, p[2])); return {"spine_03": k, "spine_02": 1 - k}
NL, NC = 7, 19; GA = np.linspace(-90 + 40, 270 - 40, NC); G = [[tronco(g_, max(1.345 - .275 * q, 1.17), .005 + .017 * min(1, q * 5) + .009 * q) * V(1, 1, 0) + V(0, 0, 1.345 - .275 * q + .030 * q * math.cos(math.radians((g_ - 90) * 1.0))) for g_ in GA] for q in np.linspace(0, 1, NL)]
pano("barra", G, "spine_02", TR_, [1, .70, .25, .08, .03, .015, .01], folga=.016, vento=.7, bate=("tronco", "bracos"), peso=1.8, dobra=.16, dentro=.6, inercia=.2); us = np.linspace(0, NC - 1, 73)
veste("barra", "barra", np.tile(us, (26, 1)), np.tile(np.linspace(0, NL - 1, 26)[:, None], (1, 73)), .009, [jaq, jaf, jae, lin], 0, 1, 2, desloca=.006, pinta_=lambda u, q: 2 if q > NL - 1.75 or u < .45 or u > NC - 1.45 else 3 if NL - 2.15 < q < NL - 1.80 else 0)
# ---------------------------------------------------------------- lança: haste de madeira escura enfaixada na pegada, lâmina de folha larga com a dobra acesa no meio
pega("l", ESC, (42, 125, 190)); pc, la, fr, pa = pega("r", ESC, (42, 125, 190)); o0 = h("hand_r"); osso_arma(o0 + (pc - o0) / ESC, "hand_r", "lanca"); c0 = pc + solta("lanca", "r"); d = la; e1 = un(np.cross(d, pa)); e2 = np.cross(d, e1); q = lambda x, a=0., b=0.: c0 + d * x + e1 * a + e2 * b
CABO, PONTA = -.60, 1.02; pt = [(*tubo([q(x) for x in np.linspace(CABO, .72, 12)], [.0165, .0175, .0175, .0165], 9), 0)]
for x in (-.54, -.38, -.18, .12, .30, .66): pt.append((*torno(q(x), d, [(-.016, .016), (-.012, .0235), (.012, .0235), (.016, .016)], 9), 1))
for x in np.arange(-.355, -.20, .020): pt.append((*torno(q(x), d, [(-.009, .017), (-.006, .0215), (.006, .0215), (.009, .017)], 9), 2))
for x in np.arange(.145, .29, .020): pt.append((*torno(q(x), d, [(-.009, .017), (-.006, .0215), (.006, .0215), (.009, .017)], 9), 2))
pt += [(*torno(q(CABO), d, [(-.050, .003), (-.020, .019), (.0, .025), (.020, .019)], 9), 1), (*torno(q(.72), d, [(-.030, .019), (-.010, .029), (.020, .027), (.045, .014)], 9), 1)]
xs = np.array([.735, .765, .805, .845, .89, .94, .985, PONTA]); w = np.array([.012, .034, .055, .060, .052, .036, .018, .001]); e = np.array([.010, .012, .013, .0125, .011, .009, .006, .001]); VV, FF = [], []
for x, a, b in zip(xs, w, e): VV += [q(x, a), q(x, 0, b), q(x, -a), q(x, 0, -b)]
FF = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(len(xs) - 1) for k in range(4)]; pt.append((np.array(VV), FF, 3))
for s in (1, -1): pt.append((*tubo([q(x, a, s * (.0145 - .005 * (x > .91))) for x, a in ((.765, 0), (.810, .012), (.845, -.013), (.88, .010), (.915, -.006), (.96, 0))], [.0065, .0075, .0065, .003], 5), 4))
for i, (a, b) in enumerate(((.020, .16), (-.018, .125))): pt.append((*tubo([q(.705, a * .6, .012), q(.66, a * 1.6, .022), q(.62, a * 2.1, .016), q(.705 - b, a * 1.9, .020)], [.008, .013, .011, .004], 5, .35), 5))      # duas penas de couro amarradas no pescoço da lança
peca("lanca", pt, [mad, lin, fai, lam, dob, jaq], "lanca"); osso_arma(q(.92), "lanca", "arma"); osso_arma(q(CABO), "lanca", "arma_b")
aparece("lanca", menos={"passinho": [0, 999], "special": [7, 999]}); M.cfg["lanca"] = dict(o=o0.tolist(), pc=pc.tolist(), la=la.tolist(), fr=fr.tolist(), pa=pa.tolist(), cabo=CABO, ponta=PONTA)
o1 = h("hand_l"); pl, ll, fl, pp = pega("l", ESC, (42, 125, 190)); M.cfg["lanca_l"] = dict(o=o1.tolist(), pc=pl.tolist(), la=ll.tolist(), fr=fl.tolist(), pa=pp.tolist())
M.cfg.update({"raios": {"quadril": (.160, .150), "barriga": (.145, .145), "peito": (.170, .125), "thigh_": (.120, .092), "calf_": (.092, .080), "foot_": (.072, .060), "upperarm_": (.084, .074), "lowerarm_": (.068, .060)}, "vento": {"idle": [0, 1.0, .1], "victory": [0, 1.8, .4], "intro": [0, 1.8, .4]}}); perfil(.010); salva(sai)
