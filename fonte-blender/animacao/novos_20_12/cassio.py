"""CÁSSIO VERDAN, o detetive de fora: cabelo castanho penteado, sobretudo caramelo aberto, colete vinho, gravata petróleo,
luvas com soqueira de luz e a pistola de deslocamento (só aparece no especial: osso "pist")."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
from varenne import aba, olhos
import bmesh
# ---- a cabeça vem de outro corpo (rosto limpo) e é refeita com traços de homem
k0 = Kit("faro0", "thallow", "Thallow_Corpo"); k0.lisa(2)
sel = ((k0.dom == "head") | ((k0.dom == "neck_01") & (k0.P[:, 2] > 1.500))) & k0.used
hF = [f for f in k0.F if sel[list(f)].all()]; ids = np.unique(np.concatenate([np.array(f) for f in hF])); mp = {int(i): n for n, i in enumerate(ids)}
HP = k0.P[ids].copy(); hF = [tuple(mp[i] for i in f) for f in hF]; HD = k0.dom[ids]
q = np.clip((1.585 - HP[:, 2]) / .035, 0, 1) * np.clip((HP[:, 2] - 1.49) / .02, 0, 1)                 # queixo: mais largo e quadrado
HP[:, 0] *= 1 + .17 * q; HP[:, 1] -= .007 * q * (HP[:, 1] < -.08); HP[:, 2] -= .004 * q * (HP[:, 1] < -.06)
b = np.exp(-((HP[:, 2] - 1.626) / .007) ** 2) * (HP[:, 1] < -.095) * (np.abs(HP[:, 0]) < .055); HP[:, 1] -= .005 * b   # sobrancelha saltada
n_ = np.exp(-((HP[:, 2] - 1.592) / .018) ** 2) * (np.abs(HP[:, 0]) < .013) * (HP[:, 1] < -.13); HP[:, 1] -= .006 * n_  # nariz mais marcado
A0, A1, ES = V(0, -.016, 1.583), V(0, -.022, 1.712), V(1.20, 1.13, 1.13)
T = lambda p: (np.asarray(p, float) - A0) * ES + A1
HP = T(HP)

k = Kit("cassio", "morrowen", "Morrowen_Corpo"); k.lisa(9)
k.inflar({"upperarm": -.010, "lowerarm": -.004, "thigh": -.010, "calf": -.008, "neck": -.016, "spine_03": -.006, "clavicle": -.010})
def afina(f):
    """corpo esguio: cada parte encolhe em direção ao próprio osso, sem mudar o comprimento"""
    R = np.zeros_like(k.P); S_ = np.zeros(len(k.P))
    for i, g in enumerate(k.gn):
        e = next((v for b_, v in f.items() if g.startswith(b_)), 1.0); w = k.W[:, i]
        if g not in k.arm.data.bones: continue
        a, c = k.h(g), k.t(g)
        if g[:5] == "spine" or g == "pelvis": a, c = V(0, -.015, 0), V(0, -.015, 1)
        d = un(c - a); eixo = a + ((k.P - a) @ d)[:, None] * d; R += w[:, None] * (eixo + (k.P - eixo) * e); S_ += w
    m = S_ > 1e-4; k.P[m] = R[m] / S_[m][:, None]; k.upd()
afina({"upperarm": .80, "lowerarm": .84, "thigh": .84, "calf": .84, "spine": .86, "pelvis": .86, "neck": .92, "clavicle": .88})
for s_, sx in (("l", 1), ("r", -1)):      # lado de fora da coxa mais raso, para nunca furar o casaco quando ele agacha
    m = (k.dom == "thigh_" + s_) & (k.P[:, 2] > .50); a, c = k.h("thigh_" + s_), k.t("thigh_" + s_); q = np.clip((a[2] - k.P[:, 2]) / (a[2] - c[2]), 0, 1); ex = a[0] + (c[0] - a[0]) * q
    d_ = (k.P[:, 0] - ex) * sx; f_ = np.clip((k.P[:, 2] - .50) / .08, 0, 1); k.P[m & (d_ > 0), 0] -= (d_ * sx * .50 * f_)[m & (d_ > 0)]
    d2 = k.P[:, 1] - (a[1] + (c[1] - a[1]) * q); mm = m & (d2 > 0); k.P[mm, 1] -= (d2 * .30 * f_)[mm]
k.upd()
pele = k.mat("pele", (.78, .52, .40)); cab = k.mat("cabelo", (.24, .13, .07)); sob = k.mat("sobretudo", (.62, .42, .24)); gola = k.mat("gola", (.30, .18, .11))
vin = k.mat("vinho", (.40, .07, .13)); cam = k.mat("camisa", (.90, .89, .86)); gra = k.mat("gravata", (.06, .30, .34)); cal = k.mat("calca", (.12, .14, .22)); cou = k.mat("couro", (.12, .07, .06))
sap = k.mat("sapato", (.38, .18, .09)); lat = k.mat("latao", (.80, .58, .22)); neo = k.mat("neon", (1.0, .28, .55), 3.0); arma = k.mat("arma", (.52, .55, .62)); esc = k.mat("escuro", (.05, .05, .08))
bra = k.mat("olho", (.95, .95, .95)); iri = k.mat("iris", (.35, .20, .08))
pz = k.h("pelvis")[2]
k.pintar([pele, cal, cou, vin], lambda c, d: 0 if d in ("head", "neck_01") else 2 if d[:4] in ("hand", "inde", "midd", "ring", "pink", "thum") else 1 if d[:5] in ("thigh", "calf_", "pelvi", "foot_", "ball_") else 3)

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
# cabelo: curto do lado, volume em cima, repartido no lado de perto e jogado para trás
def casca_cab(nome, cond, off):
    m = cond(HP); fs = [f for f in hF if m[list(f)].all()]; u = np.unique(np.concatenate([np.array(f) for f in fs])); w = {int(i): n for n, i in enumerate(u)}
    ar = {(a, b_) for f in fs for a, b_ in zip(f, f[1:] + f[:1])}; bi = sorted({x for e in ar if (e[1], e[0]) not in ar for x in e}); mb = {x: len(u) + n for n, x in enumerate(bi)}
    VV = np.vstack([HP[u] + HN[u] * off(HP[u])[:, None], HP[bi] - HN[bi] * .002]); FF = [tuple(w[i] for i in f) for f in fs] + [(w[e[1]], w[e[0]], mb[e[0]], mb[e[1]]) for e in ar if (e[1], e[0]) not in ar]
    k.peca(nome, (VV, FF), cab, "head")
ez = hc[2]; topo = HP[:, 2].max()
frente = lambda P: ez + .066 + .012 * np.clip((P[:, 1] + .14) / .03, 0, 1) * 0
casca_cab("cabelo", lambda P: ((P[:, 2] > ez + .062) & (P[:, 1] > -.150)) | ((P[:, 1] > -.088) & (P[:, 2] > ez + .012)) | ((P[:, 1] > -.060) & (P[:, 1] < -.034) & (P[:, 2] > ez - .034)) | ((P[:, 1] > -.004) & (P[:, 2] > ez - .070)),
          lambda P: .006 + .024 * np.clip((P[:, 2] - ez - .045) / .05, 0, 1) - .024 * np.exp(-((P[:, 0] + .050) / .007) ** 2) * (P[:, 2] > ez + .05))
for i in range(9):                                                                 # mechas penteadas: saem da risca e varrem para trás
    x0 = -.040 + i * .0135; a = V(x0, -.142 + abs(x0) * .30, ez + .078 - abs(x0) * .12); alto = .068 - .016 * abs(i - 3) / 3
    k.peca("mecha%d" % i, tubo(curva(a, a + V(.010, .010, alto * 1.7), V(x0 * 1.15 + .008, .030, topo + .022), 9), [.012, .023, .021, .008], 7, .75), cab, "head")

# ---- roupa
tr = lambda P, d: np.isin(d, ["spine_01", "spine_02", "spine_03", "pelvis"]) | arm(d, "clavicle")
k.casca("colete", lambda P, d: tr(P, d) & (P[:, 2] > pz - .015 - .05 * (np.abs(P[:, 0]) < .07) * (P[:, 1] < 0)) & (P[:, 2] < 1.50), .012, vin)
k.casca("peitilho", lambda P, d: (tr(P, d) | (d == "neck_01")) & (P[:, 1] < -.02) & (P[:, 2] > 1.365) & (P[:, 2] < 1.60) & (np.abs(P[:, 0]) < .012 + (P[:, 2] - 1.365) * .42), .018, cam)
cola = lambda x, z, e: (lambda i: k.P[i] + k.N[i] * e)(k.kd.find((x, -.35, z))[1])
def fita(A, B_, e):
    A, B_ = np.array(A), np.array(B_); n = len(A); nn = un(np.cross(B_[0] - A[0], A[-1] - A[0])); VV = np.vstack([A + nn * e / 2, B_ + nn * e / 2, A - nn * e / 2, B_ - nn * e / 2])
    F = [(i, i + n, i + n + 1, i + 1) for i in range(n - 1)] + [(i + 2 * n, i + 1 + 2 * n, i + 1 + 3 * n, i + 3 * n) for i in range(n - 1)]
    bd = list(range(n)) + list(range(2 * n - 1, n - 1, -1)); return VV, F + [(a, b_, b_ + 2 * n, a + 2 * n) for a, b_ in zip(bd, bd[1:] + bd[:1])]
zs = np.linspace(1.555, 1.36, 7); lg = np.interp(zs, [1.36, 1.40, 1.53, 1.555], [.030, .034, .020, .018])
gp = [cola(0, z, .046) for z in zs]; k.peca("gravata", fita([p + V(l, 0, 0) for p, l in zip(gp, lg)], [p - V(l, 0, 0) for p, l in zip(gp, lg)], .014), gra, "spine_03")
k.peca("no", elips(cola(0, 1.565, .040), (.026, .020, .022), None, 8, 6), gra, "spine_03"); k.peca("alfinete", elips(cola(0, 1.45, .060), (.016, .008, .008), None, 8, 5), neo, "spine_03")
k.peca("colarinho", [anel(V(0, -.012, z), (0, -.16, 1), r, .013, 6, 22, -66, 246, ref=(1, 0, 0)) for z, r in ((1.592, .086), (1.612, .084))], cam, "neck_01")
for z in (1.33, 1.26, 1.19, 1.12): k.peca("botao%d" % int(z * 100), elips(cola(-.004, z, .020), (.012, .008, .012), None, 8, 5), lat, "auto")
# sobretudo: costas e lados colados no corpo, frente aberta em V, abas até o joelho
abre = lambda P: np.interp(P[:, 2], [pz, 1.20, 1.40, 1.56], [.052, .057, .076, .102])
k.casca("sobretudo", lambda P, d: (tr(P, d) | arm(d, "upperarm")) & (P[:, 2] > pz + .02) & ~((P[:, 1] < -.01) & (np.abs(P[:, 0]) < abre(P))), .020, sob)
for s, sx in (("l", 1), ("r", -1)):
    k.casca("manga" + s, lambda P, d, s=s: np.isin(d, ["upperarm_" + s, "lowerarm_" + s]), .012, sob)
    a, c = k.h("lowerarm_" + s), k.t("lowerarm_" + s); L = c - a
    k.peca("punho" + s, anel(a + L * .90, L, .045, .013, 6, 16), gola, "lowerarm_" + s); k.peca("punho_c" + s, anel(a + L * .99, L, .037, .009, 6, 16), cam, "lowerarm_" + s)
    z_ = [1.565, 1.50, 1.42, 1.33, 1.24]; xi = [.084, .084, .073, .063, .056]; lp = [.028, .062, .064, .040, .010]          # lapela larga
    k.peca("lapela" + s, fita([cola(sx * x, z, .042) for x, z in zip(xi, z_)], [cola(sx * (x + w), z - .012, .046) for x, w, z in zip(xi, lp, z_)], .014), gola, "spine_03")
    u = k.h("upperarm_" + s); k.peca("ombro" + s, elips(u + V(sx * .010, .004, .004), (.064, .070, .066), None, 14, 9), sob, {"upperarm_" + s: .6, "clavicle_" + s: .4})
    ang = (-48, 93) if s == "l" else (87, 228); w = {"pelvis": .20, "thigh_" + s: .80}
    A, F, _ = aba(*ang, pz + .13, pz - .46, (.182, .142), (.274, .264), -.012, .016, n=17, m=11, onda=.045); k.peca("aba" + s, (A, F), sob, w)
    A, F, _ = aba(*ang, pz - .425, pz - .47, (.273, .262), (.280, .271), -.012, .022, n=17, m=3, onda=.045); k.peca("barra" + s, (A, F), gola, w)
    k.casca("calca" + s, lambda P, d, s=s: np.isin(d, ["thigh_" + s, "calf_" + s, "foot_" + s]) & (P[:, 2] > .075) & (P[:, 2] < .54), lambda P: np.interp(P[:, 2], [.08, .16, .34, .44, .53, .90], [.040, .036, .012, .010, .001, .001]) + .010 * (np.abs(P[:, 0] - np.sign(P[:, 0]) * .19) < .012) * (P[:, 1] < 0), cal)
    # sapato social
    k.casca("sapato" + s, lambda P, d, s=s: np.isin(d, ["foot_" + s, "ball_" + s, "calf_" + s]) & (P[:, 2] < .105), lambda P: .010 + .010 * (P[:, 2] < .03), sap)
    # luva e soqueira de luz
    ks = [k.h(f + "_01_" + s) for f in ("index", "middle", "ring", "pinky")]; hd = un(k.t("middle_01_" + s) - k.h("hand_" + s)); la = un(ks[3] - ks[0]); do = un(np.cross(hd, la)); do = do * (1 if do[2] > 0 else -1)
    q = [p + do * .026 + hd * .010 for p in ks]; e0, e1 = q[0] - la * .014, q[3] + la * .014
    k.peca("soqueira" + s, [(*tubo([e0 - hd * .022, e1 - hd * .022], .016, 6), 0)] + [(*elips(p, (.015, .015, .015), None, 8, 6), 1) for p in q], [lat, neo], "hand_" + s)
    k.peca("faixa_luz" + s, tubo([e0, e1], .010, 6), neo, "hand_" + s)
k.peca("gola_alta", [anel(V(0, .004, z), (0, -.26, 1), r, .015, 6, 26, -40, 220, ref=(1, 0, 0)) for z, r in ((1.555, .108), (1.580, .104), (1.604, .103))], gola, {"spine_03": .5, "neck_01": .5})
k.peca("cinto", anel(V(0, -.014, pz + .015), (0, .06, 1), .140, .012, 6, 26, sy=.80, ref=(1, 0, 0)), cou, "pelvis")
# ---- pistola de deslocamento: só aparece quando o osso dela cresce
h0 = k.h("hand_r"); hd = un(k.t("middle_01_r") - h0); up = un(V(0, 0, 1) - hd * hd[2]); la = np.cross(hd, up); c0 = h0 + hd * .080; Q = lambda a, b_: c0 + hd * a + up * b_
bpy.context.view_layer.objects.active = k.arm; bpy.ops.object.mode_set(mode="EDIT"); eb = k.arm.data.edit_bones.new("pist"); eb.head = tuple(c0); eb.tail = tuple(c0 + hd * .2); eb.parent = k.arm.data.edit_bones["hand_r"]; eb.use_deform = True; bpy.ops.object.mode_set(mode="OBJECT")
k.peca("pistola", [(*tubo([Q(-.012, -.075), Q(.0, .055)], .024, 7), 1), (*tubo([Q(-.075, .090), Q(.060, .090), Q(.170, .090)], [.026, .046, .040], 10), 0), (*tubo([Q(.170, .090), Q(.225, .090)], [.030, .058], 10), 0),
                   (*anel(Q(.050, .030), la, .030, .007, 4, 10), 0)] + [(*anel(Q(x, .090), hd, .052, .009, 5, 14), 2) for x in (.030, .150)], [arma, cou, lat], "pist")
k.peca("pist_luz", [elips(Q(.226, .090), (.016, .046, .046), (hd, la, up), 10, 6), elips(Q(.090, .134), (.046, .024, .020), (hd, la, up), 8, 5)] + [anel(Q(x, .090), hd, .049, .008, 4, 12) for x in (.075, .100, .125)], neo, "pist")
# tira do corpo a cabeça antiga
bm = bmesh.new(); bm.from_mesh(k.body.data); bm.verts.ensure_lookup_table()
fora = (k.dom == "head") | ((k.dom == "neck_01") & (k.P[:, 2] > 1.625)); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(fora)[0]], context="VERTS"); bm.to_mesh(k.body.data); bm.free()
k.salvar(1.02)
