"""THOR, o deus do trovão: corpo próprio (não é mais o Ogrum recolorido). Desenho nosso, tirado da mitologia: barba ruiva
bifurcada com argolas, trança, manto azul-tempestade com gola de lã de bode, cota de escamas, cinto da força em nó,
luvas de ferro com runas e o martelo de cabo curto (osso "mart", some quando ele arremessa)."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
from varenne import aba
import bmesh
rng = np.random.default_rng(7)
# ---- a cabeça vem de outro corpo (rosto limpo) e é refeita com traços de homem
k0 = Kit("thor0", "thallow", "Thallow_Corpo"); k0.lisa(2)
sel = ((k0.dom == "head") | ((k0.dom == "neck_01") & (k0.P[:, 2] > 1.500))) & k0.used
hF = [f for f in k0.F if sel[list(f)].all()]; ids = np.unique(np.concatenate([np.array(f) for f in hF])); mp = {int(i): n for n, i in enumerate(ids)}
HP = k0.P[ids].copy(); hF = [tuple(mp[i] for i in f) for f in hF]; HD = k0.dom[ids]
q = np.clip((1.585 - HP[:, 2]) / .035, 0, 1) * np.clip((HP[:, 2] - 1.49) / .02, 0, 1)                 # queixo: mais largo e quadrado
HP[:, 0] *= 1 + .22 * q; HP[:, 1] -= .007 * q * (HP[:, 1] < -.08); HP[:, 2] -= .004 * q * (HP[:, 1] < -.06)
b = np.exp(-((HP[:, 2] - 1.626) / .007) ** 2) * (HP[:, 1] < -.095) * (np.abs(HP[:, 0]) < .055); HP[:, 1] -= .005 * b   # sobrancelha saltada
n_ = np.exp(-((HP[:, 2] - 1.592) / .018) ** 2) * (np.abs(HP[:, 0]) < .013) * (HP[:, 1] < -.13); HP[:, 1] -= .006 * n_  # nariz mais marcado
A0, A1, ES = V(0, -.016, 1.583), V(0, -.022, 1.712), V(1.20, 1.13, 1.13)
T = lambda p: (np.asarray(p, float) - A0) * ES + A1
HP = T(HP)

k = Kit("thor", "morrowen", "Morrowen_Corpo"); k.lisa(7)
k.inflar({"upperarm": .014, "lowerarm": .012, "thigh": .012, "calf": .010, "neck": .006, "spine_03": .014, "spine_02": .010, "clavicle": .012})
def afina(f):
    """corpo largo: cada parte cresce em volta do próprio osso, sem mudar o comprimento"""
    R = np.zeros_like(k.P); S_ = np.zeros(len(k.P))
    for i, g in enumerate(k.gn):
        e = next((v for b_, v in f.items() if g.startswith(b_)), 1.0); w = k.W[:, i]
        if g not in k.arm.data.bones: continue
        a, c = k.h(g), k.t(g)
        if g[:5] == "spine" or g == "pelvis": a, c = V(0, -.015, 0), V(0, -.015, 1)
        d = un(c - a); eixo = a + ((k.P - a) @ d)[:, None] * d; R += w[:, None] * (eixo + (k.P - eixo) * e); S_ += w
    m = S_ > 1e-4; k.P[m] = R[m] / S_[m][:, None]; k.upd()
afina({"upperarm": 1.36, "lowerarm": 1.30, "thigh": 1.22, "calf": 1.20, "spine_03": 1.30, "spine_02": 1.26, "spine_01": 1.20, "pelvis": 1.13, "neck": 1.28, "clavicle": 1.24})
pele = k.mat("pele", (.80, .52, .40)); cab = k.mat("cabelo", (.70, .20, .06)); man = k.mat("manto", (.10, .13, .30)); la_ = k.mat("la", (.82, .78, .70)); esc = k.mat("escuro", (.05, .05, .08))
tun = k.mat("tunica", (.16, .17, .24)); esm = k.mat("escama", (.46, .50, .58)); cou = k.mat("couro", (.30, .17, .10)); bro = k.mat("bronze", (.74, .48, .18)); fer = k.mat("ferro", (.24, .26, .34))
cal = k.mat("calca", (.34, .30, .28)); luz = k.mat("raio", (.35, .75, 1.0), 3.0); bra = k.mat("olho", (.95, .95, .95)); iri = k.mat("iris", (.10, .40, .80))
pz = k.h("pelvis")[2]
k.pintar([pele, cal, fer, tun], lambda c, d: 0 if d in ("head", "neck_01") or d[:8] == "upperarm" else 2 if d[:4] in ("hand", "inde", "midd", "ring", "pink", "thum") else 1 if d[:5] in ("thigh", "calf_", "foot_", "ball_") else 3)

# cabeça nova no lugar
W = np.zeros((len(HP), len(k.gn))); W[HD == "head", k.idx("head")] = 1; W[HD != "head", k.idx("neck_01")] = 1
hob = k.obj("cabeca", HP, hF, W, [pele]); HN = np.array([v.normal for v in hob.data.vertices]); hkd = kdtree.KDTree(len(HP))
for i, p in enumerate(HP): hkd.insert(p, i)
hkd.balance()
olho_z = 1.6115; hc = T(V(0, -.045, olho_z))
gr = lambda x, z, e: (lambda i: HP[i] + HN[i] * e)(hkd.find(tuple(hc + V(x, -.14 + 1.1 * max(0, abs(x) - .03), z)))[1])
for sx in (1, -1):
    k.peca("olho%d" % sx, tubo([gr(sx * x, z, .002) for x, z in ((.020, .0), (.032, .001), (.045, .001), (.058, -.001))], [.004, .0085, .0085, .003], 6), bra, "head")
    k.peca("iris%d" % sx, elips(gr(sx * .043, .001, .012), (.0125, .0120, .0125), None, 8, 6), iri, "head")
    k.peca("cilio%d" % sx, tubo([gr(sx * x, z, .007) for x, z in ((.018, .006), (.034, .011), (.048, .010), (.060, .004))], [.004, .0065, .0070, .004], 5), esc, "head")
    k.peca("sobrancelha%d" % sx, tubo([gr(sx * x, z, .006) for x, z in ((.013, .021), (.030, .025), (.050, .026), (.066, .019))], [.007, .0095, .0085, .004], 6), cab, "head")
    k.peca("orelha%d" % sx, elips(T(V(sx * .070, -.012, 1.602)), (.012, .021, .034), None, 10, 7), pele, "head")

# ---- cabelo puxado para trás, com volume, e uma trança grossa nas costas
def casca_cab(nome, cond, off):
    m = cond(HP); fs = [f for f in hF if m[list(f)].all()]; u = np.unique(np.concatenate([np.array(f) for f in fs])); w = {int(i): n for n, i in enumerate(u)}
    ar = {(a, b_) for f in fs for a, b_ in zip(f, f[1:] + f[:1])}; bi = sorted({x for e in ar if (e[1], e[0]) not in ar for x in e}); mb = {x: len(u) + n for n, x in enumerate(bi)}
    VV = np.vstack([HP[u] + HN[u] * off(HP[u])[:, None], HP[bi] - HN[bi] * .002]); FF = [tuple(w[i] for i in f) for f in fs] + [(w[e[1]], w[e[0]], mb[e[0]], mb[e[1]]) for e in ar if (e[1], e[0]) not in ar]
    k.peca(nome, (VV, FF), cab, "head")
ez = hc[2]; topo = HP[:, 2].max()
casca_cab("cabelo_b", lambda P: ((P[:, 2] > ez + .058) & (P[:, 1] > -.148)) | ((P[:, 1] > -.086) & (P[:, 2] > ez + .004)) | ((P[:, 1] > -.050) & (P[:, 2] > ez - .080)),
          lambda P: .007 + .006 * np.clip((P[:, 2] - ez - .045) / .05, 0, 1) + .006 * (P[:, 1] > -.02))
for i in range(11):
    x0 = -.062 + i * .0124; a = V(x0, -.142 + abs(x0) * .55, ez + .074 - abs(x0) * .25)
    k.peca("mecha%d" % i, tubo(curva(a, V(x0 * 1.5, -.060, topo + .098 - abs(x0) * .5 + rng.uniform(-.012, .014)), V(x0 * 1.3, .125 + rng.uniform(-.02, .04), topo - .035 + rng.uniform(-.03, .03)), 10), [.012, .021, .018, .004], 6, .8), cab, "head")
for sx in (1, -1):
    for i in range(4): a = V(sx * (.074 + .003 * i), -.100 + .020 * i, ez + .040 - .022 * i); k.peca("lado%d%d" % (sx, i), tubo(curva(a, V(sx * .118, -.010, ez + .026 - .02 * i), V(sx * .070, .125 + .012 * (i % 2), ez - .006 - .030 * i), 8), [.008, .018, .015, .004], 6, .8), cab, "head")
tr = curva(V(0, .112, ez + .010), V(0, .235, ez - .090), V(0, .205, ez - .330), 10)
W2 = lambda t: {"head": 1 - t, "spine_03": t}
for i, p in enumerate(tr): k.peca("tranca%d" % i, elips(p + V(.012 * (-1) ** i, 0, 0), np.array([.034, .032, .030]) * (1 - .03 * i), None, 9, 6), cab, W2(min(.85, i / 10)))
k.peca("tranca_an", anel(tr[-1] - V(0, 0, .022), (0, 0, 1), .020, .010, 6, 12), bro, "spine_03"); k.peca("tranca_p", elips(tr[-1] - V(0, 0, .055), (.018, .018, .038), None, 8, 6), cab, "spine_03")
# ---- barba: base cheia colada no queixo, mechas, bigode e duas pontas trançadas com argola
bz = ez - .062
casca_cab("barba", lambda P: ((P[:, 2] < ez - .046) & (P[:, 2] > ez - .150) & (P[:, 1] < -.040) & ~((np.abs(P[:, 0]) < .024) & (P[:, 2] > ez - .078) & (P[:, 2] < ez - .066) & (P[:, 1] < -.13))) | ((np.abs(P[:, 0]) > .052) & (P[:, 1] < -.040) & (P[:, 1] > -.100) & (P[:, 2] < ez + .010) & (P[:, 2] > ez - .15)),
          lambda P: .012 + .016 * np.clip((ez - .060 - P[:, 2]) / .05, 0, 1))
for i in range(15):
    t = math.radians(-78 + i * 156 / 14); a = V(math.sin(t) * .068, -.055 - math.cos(t) * .098, ez - .092 + .030 * abs(math.sin(t))); c = V(math.sin(t) * .045, a[1] - .020 + .02 * abs(math.sin(t)), ez - .205 + .055 * abs(math.sin(t)) + rng.uniform(-.012, .012))
    k.peca("barba%d" % i, tubo(curva(a, (a + c) / 2 + V(math.sin(t) * .020, -.024 * math.cos(t), 0), c, 7), [.014, .023, .018, .004], 6, .85), cab, {"head": .85, "neck_01": .15})
for sx in (1, -1):
    k.peca("bigode%d" % sx, tubo(curva(V(sx * .004, -.176, ez - .056), V(sx * .046, -.180, ez - .054), V(sx * .070, -.140, ez - .112), 8), [.010, .015, .013, .004], 6), cab, "head")
    q0 = V(sx * .024, -.168, ez - .175)
    for i in range(4): k.peca("ponta%d%d" % (sx, i), elips(q0 + V(sx * .004 * i, -.002 * i, -.026 * i), (.020 - .0015 * i, .020 - .0015 * i, .019), None, 8, 6), cab, {"head": .8, "spine_03": .2})
    k.peca("argola%d" % sx, anel(q0 + V(sx * .015, -.008, -.098), (0, 0, 1), .016, .010, 6, 12), bro, {"head": .8, "spine_03": .2}); k.peca("fio%d" % sx, elips(q0 + V(sx * .016, -.008, -.122), (.013, .013, .024), None, 7, 5), cab, {"head": .8, "spine_03": .2})

# ---- túnica curta, cota de escamas no peito, cinto da força em nó
tr_ = lambda P, d: np.isin(d, ["spine_01", "spine_02", "spine_03", "pelvis"]) | arm(d, "clavicle")
k.casca("tunica_c", lambda P, d: tr_(P, d) & (P[:, 2] > pz - .03) & (P[:, 2] < 1.54), .012, tun)
tid = [i for i in np.where(k.used)[0] if k.dom[i][:5] == "spine" or k.dom[i] == "pelvis"]; tkd = kdtree.KDTree(len(tid))
for i in tid: tkd.insert(k.P[i], int(i))
tkd.balance()
def cola(p, e): i = tkd.find(tuple(p))[1]; return k.P[i] + k.N[i] * e, k.N[i]
g = []
for r, z in enumerate(np.arange(1.13, 1.47, .042)):
    n = 11 + int((z - 1.13) * 12)
    for i in range(n):
        t = math.radians(-168 + 336 * (i + .5 * (r % 2)) / n) ; p, n_v = cola(V(math.sin(t) * .30, -.01 - math.cos(t) * .30, z), .026)
        if abs(p[2] - z) > .05: continue
        o = un(V(n_v[0], n_v[1], 0)); tg = un(np.cross(V(0, 0, 1), o)); g.append(elips(p, (.030, .010, .031), (tg, o, V(0, 0, 1)), 8, 5))
ew = np.vstack([np.repeat(k.W[tkd.find(tuple(q[0].mean(0)))[1]][None], len(q[0]), 0) for q in g]); n0 = 0; EF = []
for q in g: EF += [tuple(i + n0 for i in f) for f in q[1]]; n0 += len(q[0])
k.obj("escamas", np.vstack([q[0] for q in g]), EF, ew, [esm])
A, F, _ = aba(-180, 180, pz + .03, pz - .27, (.206, .172), (.296, .268), -.012, .016, n=33, m=8, onda=.05)
VV = np.asarray(A); lr = np.clip(.5 + VV[:, 0] / .16, 0, 1); q = np.clip((pz + .03 - VV[:, 2]) / .16, 0, 1) * .82
W = np.zeros((len(VV), len(k.gn))); W[:, k.idx("pelvis")] = 1 - q; W[:, k.idx("thigh_l")] = q * lr; W[:, k.idx("thigh_r")] = q * (1 - lr); k.obj("saia", VV, F, W, [tun])
A, F, _ = aba(-180, 180, pz - .235, pz - .285, (.293, .264), (.300, .273), -.012, .024, n=33, m=3, onda=.05); VV = np.asarray(A); lr = np.clip(.5 + VV[:, 0] / .16, 0, 1)
W = np.zeros((len(VV), len(k.gn))); W[:, k.idx("pelvis")] = .18; W[:, k.idx("thigh_l")] = .82 * lr; W[:, k.idx("thigh_r")] = .82 * (1 - lr); k.obj("saia_b", VV, F, W, [bro])
for dz, r in ((.052, .200), (.020, .205), (-.012, .202)): k.peca("cinto%d" % int(dz * 100), anel(V(0, -.014, pz + dz), (0, .06, 1), r, .018, 7, 30, sy=.82, ref=(1, 0, 0)), cou if dz != .020 else bro, "pelvis")
for a0, sg in ((25, 1), (155, -1)): k.peca("no%d" % sg, anel(V(sg * .026, -.196, pz + .020), (0, 1, 0), .036, .013, 6, 18), bro, "pelvis")
k.peca("no_c", elips(V(0, -.214, pz + .020), (.018, .014, .018), None, 8, 6), luz, "pelvis")
for sx in (1, -1): k.peca("pendao%d" % sx, placa([V(sx * .020 - .026, -.214, pz - .02), V(sx * .020 + .026, -.214, pz - .02), V(sx * .030 + .022, -.244, pz - .23), V(sx * .030, -.250, pz - .27), V(sx * .030 - .022, -.244, pz - .23)], .014), cou, {"pelvis": .5, "thigh_" + ("l" if sx > 0 else "r"): .5})

for s, sx in (("l", 1), ("r", -1)):
    # braço nu com bracelete; antebraço e mão de ferro, com a runa acesa
    a, c = k.h("upperarm_" + s), k.t("upperarm_" + s); k.peca("bracel" + s, anel(a + (c - a) * .60, c - a, .086, .013, 6, 18), bro, "upperarm_" + s)
    a, c = k.h("lowerarm_" + s), k.t("lowerarm_" + s); L = c - a; d_, e1, e2 = base3(L)
    k.peca("luva" + s, [(*tubo([a + L * .16, a + L * .34, a + L * .70, a + L * 1.02], [.076, .094, .078, .068], 10), 0), (*anel(a + L * .20, d_, .088, .014, 6, 18), 1), (*anel(a + L * .98, d_, .071, .013, 6, 18), 1)], [fer, bro], "lowerarm_" + s)
    for j in range(3):
        an = 2 * math.pi * j / 3 + .5; o = e1 * math.cos(an) + e2 * math.sin(an); tg = np.cross(d_, o); p = a + L * .56 + o * .086
        k.peca("runa%s%d" % (s, j), [tubo([p - d_ * .040, p + d_ * .040], .006, 5), tubo([p + d_ * .030, p + tg * .022 + d_ * .008, p - d_ * .008], .006, 5)], luz, "lowerarm_" + s)
    h0 = k.h("hand_" + s); hd = un(k.t("middle_01_" + s) - h0); up = un(V(0, 0, 1) - hd * hd[2]); la = np.cross(hd, up)
    k.peca("dorso" + s, [(*caixa(h0 + hd * .052, (.050, .052, .040), (la, hd, up)), 0)] + [(*elips(k.h(f + "_01_" + s) + up * .012, (.018, .018, .018), None, 8, 6), 1) for f in ("index", "middle", "ring", "pinky")], [fer, bro], "hand_" + s)
    # calça, faixas cruzadas e bota de couro com lã na boca
    k.casca("bota" + s, lambda P, d, s=s: np.isin(d, ["foot_" + s, "ball_" + s, "calf_" + s]) & (P[:, 2] < .36), lambda P: .018 + .010 * (P[:, 2] < .04), cou)
    a, c = k.h("calf_" + s), k.t("calf_" + s); L = c - a
    k.peca("bocal" + s, [elips(a + L * .24 + V(math.cos(t) * .066, .010 + math.sin(t) * .066, rng.uniform(-.008, .008)), (.026, .026, .030), None, 7, 5) for t in np.linspace(0, 2 * math.pi, 11)[:-1]], la_, "calf_" + s)
    for j in range(3): k.peca("tira%s%d" % (s, j), anel(a + L * (.42 + .17 * j) + V(0, .006, 0), un(L + V(0, .16 * (-1) ** j, 0)), .068 - .006 * j, .009, 5, 18), bro if j == 1 else cou, "calf_" + s)
# ---- manto: cai das costas até a panturrilha, com cadeia própria de ossos para balançar
bpy.context.view_layer.objects.active = k.arm; bpy.ops.object.mode_set(mode="EDIT"); E = k.arm.data.edit_bones; pai = E["spine_03"]
CZ = [1.50, 1.20, .90, .60, .34]
for i in range(4):
    e = E.new("manto_%d" % i); e.head = (0, .13 + .045 * i, CZ[i]); e.tail = (0, .13 + .045 * (i + 1), CZ[i + 1]); e.parent = pai; e.use_deform = True; pai = e
h0 = k.h("hand_r"); hd = un(k.t("middle_01_r") - h0); up = un(V(0, 0, 1) - hd * hd[2]); la = np.cross(hd, up); c0 = h0 + hd * .080
e = E.new("mart"); e.head = tuple(c0); e.tail = tuple(c0 + up * .2); e.parent = E["hand_r"]; e.use_deform = True; bpy.ops.object.mode_set(mode="OBJECT")
def manto(nome, z0, z1, r0, r1, m, mat, esp, a0=2, a1=178):
    A, F, _ = aba(a0, a1, z0, z1, r0, r1, .0, esp, n=23, m=m, onda=.075); VV = np.asarray(A)
    W = np.zeros((len(VV), len(k.gn) + 4)); ii = [k.idx("manto_%d" % i) for i in range(4)]; i3 = k.idx("spine_03"); W = np.zeros((len(VV), len(k.gn)))
    t = np.interp(-VV[:, 2], [-1.52, -1.35, -1.05, -.75, -.47], [-1, 0, 1, 2, 3])
    for n_, b in enumerate([i3] + ii): W[:, b] = np.clip(1 - np.abs(t - (n_ - 1)), 0, 1)
    W[t >= 3, ii[3]] = 1; k.obj(nome, VV, F, W, [mat])
manto("manto_a", 1.535, .36, (.265, .165), (.350, .400), 18, man, .018)
manto("manto_b", .405, .35, (.347, .388), (.353, .405), 3, bro, .026)
# gola de lã de bode: tufos grossos nos ombros, fechada na frente por um broche de chifre
g = []
for lay, (rx, ry, z, n, r) in enumerate(((.262, .182, 1.505, 28, .062), (.222, .160, 1.555, 24, .058), (.172, .132, 1.600, 20, .046))):
    for i in range(n):
        t = 2 * math.pi * (i + .5 * lay) / n; fr = max(0, -math.sin(t)); p = V(math.cos(t) * rx, .012 + math.sin(t) * ry - .012 * fr, z - .062 * fr + rng.uniform(-.008, .008)); o = un(V(math.cos(t), math.sin(t), -.75))
        g.append(tubo(curva(p - o * .02, p + o * .030 + V(0, 0, .012), p + o * (.088 + rng.uniform(-.014, .020)), 6), [r * .7, r, r * .72, r * .10], 6, .8))
k.peca("gola", g, la_, {"spine_03": .70, "clavicle_l": .15, "clavicle_r": .15})
bp = V(0, -.250, 1.430)
for sx in (1, -1): k.peca("chifre%d" % sx, tubo(curva(bp + V(sx * .010, -.020, 0), bp + V(sx * .075, -.040, .034), bp + V(sx * .070, -.030, -.044), 9), [.017, .015, .010, .003], 7), bro, "spine_03")
k.peca("broche", elips(bp + V(0, -.028, 0), (.022, .014, .022), None, 9, 6), luz, "spine_03")
# ---- martelo: cabo curto de couro, cabeça de ferro larga com cantos cortados, cinta de bronze e veios acesos
Q = lambda x, y, z: c0 + hd * x + la * y + up * z; ex = (hd, la, up); hz = .235
k.peca("cabo", [(*tubo([Q(0, 0, -.085), Q(0, 0, hz - .05)], .019, 7), 0), (*anel(Q(0, 0, -.092), la, .022, .008, 5, 12), 1)] + [(*anel(Q(0, 0, z), up, .020, .006, 5, 10), 1) for z in (-.060, .060, .120)], [cou, bro], "mart")
k.peca("cabeca_m", [(*caixa(Q(0, 0, hz), (.135, .070, .070), ex, .78), 0)] + [(*caixa(Q(x, 0, hz), (.020, .077, .077), ex, .9), 1) for x in (-.070, .070)], [fer, bro], "mart")
k.peca("veios", [tubo([Q(x0, sy * .073, hz + z0), Q(x0 + .016, sy * .073, hz + z0 - .026), Q(x0 - .006, sy * .073, hz + z0 - .034), Q(x0 + .012, sy * .073, hz + z0 - .070)], .007, 5) for sy in (1, -1) for x0, z0 in ((-.008, .038),)] + [tubo([Q(-.040, 0, hz + .072), Q(.0, .018, hz + .072), Q(.010, -.014, hz + .072), Q(.042, .004, hz + .072)], .007, 5)], luz, "mart")
# tira do corpo a cabeça antiga
bm = bmesh.new(); bm.from_mesh(k.body.data); bm.verts.ensure_lookup_table()
fora = (k.dom == "head") | ((k.dom == "neck_01") & (k.P[:, 2] > 1.625)); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(fora)[0]], context="VERTS"); bm.to_mesh(k.body.data); bm.free()
k.salvar(1.10)
