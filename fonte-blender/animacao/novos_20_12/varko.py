import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
import varko_armas as VA
LOBO = "lobo" in sys.argv
k = Kit("varko_lobo" if LOBO else "varko", "iskra", "Body"); rng = np.random.default_rng(7)
k.inflar({"upperarm": .010, "lowerarm": .008, "clavicle": .012, "spine_03": .012, "calf": .006, "hand": .006})
m = np.isin(k.dom, ["spine_03", "spine_02"]) & (k.P[:, 1] < -0.09)      # peito mais chato
k.P[m, 1] = -0.09 + (k.P[m, 1] + 0.09) * 0.25; k.upd()
pele = k.mat("pele", (.62, .40, .30)); malha = k.mat("malha", (.05, .05, .06)); calca = k.mat("calca", (.30, .30, .33))
lona = k.mat("lona", (.28, .30, .14)); ferr = k.mat("ferrugem", (.55, .20, .06)); aco = k.mat("aco", (.45, .47, .5))
borr = k.mat("borracha", (.04, .04, .045)); pano = k.mat("pano", (.55, .07, .05)); cinza = k.mat("cinza", (.42, .4, .45))
preto = k.mat("preto", (.04, .035, .05)); branco = k.mat("branco", (.85, .85, .85))
osso = k.mat("osso", (.78, .70, .55)); olho = k.mat("brasa", (1, .16, .03), 4.0)
cab, pta = (branco, preto) if LOBO else (preto, cinza)
k.pintar([malha, pele], lambda c, d: 1 if d in ("head", "neck_01") or (not LOBO and d[:4] in ("inde", "midd", "ring", "pink", "thum")) else 0)
pz = k.h("pelvis")[2]; sp = k.h("spine_03")[2]
# ossos extras: o cachecol, o manto e a cauda balançam (antes eram rígidos e entravam no chão na queda)
VA.ossos(k.arm, [("lenco", (0, .13, 1.41), (0, .30, 1.41), "spine_03")] + ([("manto", (0, .09, 1.36), (0, .30, 1.30), "spine_03"), ("cauda", (0, .10, pz), (0, .30, pz), "pelvis")] + VA.soltos() if LOBO else []))
k.casca("calca", lambda P, d: ((d == "pelvis") | arm(d, "thigh", "calf")) & (P[:, 2] > .24) & (P[:, 2] < pz + .05),
        lambda P: .016 + .030 * np.exp(-((P[:, 2] - .36) / .10) ** 2) + .012 * np.exp(-((P[:, 2] - .70) / .12) ** 2), calca)
if not LOBO:
    k.casca("bota", lambda P, d: arm(d, "foot", "ball", "calf") & (P[:, 2] < .27),
            lambda P: .016 + .010 * (P[:, 2] < .05) + .012 * (P[:, 2] > .23), borr)
    for s in "lr": k.peca("biqueira" + s, elips(k.h("ball_" + s) + V(0, -.045, .022), (.052, .055, .036)), aco, "ball_" + s)
for s, sx in (("l", 1), ("r", -1)):
    a, b = k.h("calf_" + s), k.t("calf_" + s)
    for q in (.50, .62): k.peca("tira%s%d" % (s, q * 100), anel(a + (b - a) * q, b - a, .066, .010, 6, 18), pano if q < .6 else borr, "calf_" + s)
    k.peca("joelheira" + s, caixa(a + V(0, -.07, .01), (.048, .020, .060)), ferr if sx < 0 else aco, "calf_" + s)
k.peca("cinto", anel(V(0, -.012, pz + .03), (0, .1, 1), .150, .017, 6, 28, sy=.78, ref=(1, 0, 0)), borr, "pelvis")
k.peca("bolsa", caixa(V(-.175, .03, pz - .06), (.035, .065, .065)), lona, "pelvis")
k.peca("bolsa2", caixa(V(-.212, .03, pz - .03), (.008, .05, .022)), aco, "pelvis")
# casaco curto de lona remendada
tor = lambda P, d: np.isin(d, ["spine_01", "spine_02", "spine_03"]) | arm(d, "clavicle")
k.casca("casaco", lambda P, d: (tor(P, d) | np.isin(d, ["upperarm_l", "lowerarm_l", "upperarm_r"])) & (P[:, 2] > sp - .10) & (P[:, 2] < 1.40) & ~((np.abs(P[:, 0]) < .045) & (P[:, 1] < -.03)),
        lambda P: .020 + .012 * np.exp(-((P[:, 2] - sp + .10) / .03) ** 2), lona)
k.casca("remendo", lambda P, d: tor(P, d) & (P[:, 0] < -.06) & (P[:, 2] > sp - .02) & (P[:, 2] < sp + .08) & (P[:, 1] < .0), .028, ferr)
k.casca("remendo2", lambda P, d: (d == "upperarm_r") & (P[:, 2] > 1.21) & (P[:, 2] < 1.27), .030, ferr)
# gola: pneu cortado, com as travas da banda de rodagem
gc = V(0, .005, 1.405); d = un(V(0, -.35, 1)); ax = V(1, 0, 0); by = np.cross(d, ax); R = .135; trav = []
for i in range(16):
    t = 2 * math.pi * i / 16; e = un(ax * math.cos(t) + by * math.sin(t))
    trav.append(caixa(gc + e * (R + .040), (.016, .009, .034), (np.cross(d, e), e, d)))
k.peca("gola", anel(gc, d, R, .040, 10, 30, sx=1.05, sy=.95, ref=(1, 0, 0)), borr, "spine_03")
k.peca("gola_travas", trav, cinza, "spine_03")
for i, (x, L, zz) in enumerate(((-.05, .42, .05), (.06, .34, -.02))):      # cachecol rasgado
    p = curva(V(x, .13, 1.41), V(x * 1.4, .13 + L * .75, 1.42 + zz), V(x * 1.8, .13 + L, 1.22 + zz), 9)
    k.peca("cachecol%d" % i, tubo(p, [.036, .050, .046, .034, .012], 6, .25, eixo=(0.4, 0, 1)), pano, "lenco")
# manopla de sucata no braço da frente
a, b = k.h("lowerarm_r"), k.t("lowerarm_r")
k.peca("manopla", [tubo([a + (b - a) * (q - .10), a + (b - a) * (q + .11)], [r, r * .90], 8) for q, r in ((.30, .060), (.52, .066), (.76, .062))], aco, "lowerarm_r")
k.peca("rebites", [caixa(a + (b - a) * (.2 + .16 * i) + un(V(-.9, .35, .3)) * .066, (.016, .012, .016)) for i in range(5)], ferr, "lowerarm_r")
h0 = k.h("hand_r"); hd = un(k.t("middle_01_r") - h0); lado = un(np.cross(hd, V(0, 0, 1)))
k.peca("dorso", caixa(h0 + hd * .055 + V(-.012, 0, .020), (.045, .052, .018), (lado, hd, np.cross(lado, hd))), ferr, "hand_r")
if LOBO:      # garras nas mãos e patas
    for s in "lr":
        for fi in ("index", "middle", "ring", "pinky"):
            o = fi + "_03_" + s; a, b = k.h(o), k.t(o); q = un(b - a)
            k.peca("garra_" + o, tubo(curva(a, b + q * .02, b + q * .075 + V(0, 0, -.03), 5), [.013, .012, .002], 6), osso, o)
        fb = k.h("ball_" + s)
        k.casca("pata" + s, lambda P, d, s=s: np.isin(d, ["foot_" + s, "ball_" + s, "calf_" + s]) & (P[:, 2] < .25),
                lambda P: .016 + .014 * (P[:, 1] < -.06), borr)
        for x in (-.042, 0, .042):
            k.peca("unha%s%d" % (s, x * 1000), tubo(curva(fb + V(x, -.05, .035), fb + V(x * 1.3, -.12, .06), fb + V(x * 1.4, -.17, .004), 6), [.024, .020, .003], 6), osso, "ball_" + s)
# ---- cabeça
hc = V(0, -.045, 1.585)
for sx in (1, -1): k.peca("olho%d" % sx, elips(hc + V(sx * .046, -.104, .002), (.018, .020, .012)), olho, "head")
us = em_volta(rng, 70 if LOBO else 46, lambda u: not ((LOBO and u[1] < -.05) or u[2] < -.05 - .35 * (u[1] > .2) or (u[1] < -.45 and u[2] < .42)))
pts = [hc + u * V(.078, .092, .098) + V(0, .015, 0) for u in us]
dirs = [un(u * V(.8, .9, .8) + V(0, .55, .35)) if u[1] > -.4 else un(u * V(.8, .5, .6) + V(0, -.25, .15)) for u in us]
k.peca("cabelo", mechas(rng, pts, dirs, .23 if LOBO else .125, .040 if LOBO else .036, V(0, .12, -.35), .30), [cab, pta], "head")
k.casca("couro_cab", lambda P, d: (d == "head") & ((P[:, 2] > 1.625) | ((P[:, 1] > -.035) & (P[:, 2] > 1.53))), .010, cab)
if LOBO:
    # crânio de lobo montado com chapas, por cima do rosto: focinho comprido e boca aberta
    O = hc + V(0, -.02, .02); F_ = 1.30; m = lambda nome, g, mt: k.peca(nome, cresce(g, O, F_), mt, "head")
    up = (V(1, 0, 0), un(V(0, 1, .12)), un(V(0, -.12, 1))); dn = (V(1, 0, 0), un(V(0, 1, -.42)), un(V(0, .42, 1)))
    m("cranio", [caixa(hc + V(0, -.045, .062), (.074, .070, .034)), caixa(hc + V(0, .010, .050), (.080, .060, .050))], aco)
    m("focinho", [caixa(hc + V(0, -.180, .032), (.040, .100, .026), up)], aco); m("nariz", [caixa(hc + V(0, -.280, .040), (.028, .018, .022))], borr)
    m("placas_f", [caixa(hc + V(sx * .044, -.175, .022), (.009, .085, .015), up) for sx in (1, -1)], ferr)
    m("mandibula", [caixa(hc + V(0, -.140, -.085), (.034, .100, .014), dn)], ferr)
    m("dentes", [tubo([hc + V(sx * .036, y, .010), hc + V(sx * .036, y - .006, -.034)], [.015, .002], 5) for sx in (1, -1) for y in (-.265, -.215, -.165, -.115)] +
                [tubo([hc + V(sx * .032, y, -.070 + (y + .10) * .40), hc + V(sx * .032, y - .004, -.032 + (y + .10) * .40)], [.013, .002], 5) for sx in (1, -1) for y in (-.215, -.165, -.115)], osso)
    m("orelhas", [placa([hc + V(sx * .035, -.030, .085), hc + V(sx * .085, .050, .070), hc + V(sx * .080, .085, .230)], .03) for sx in (1, -1)], ferr)
    for sx in (1, -1): m("olhoL%d" % sx, [elips(hc + V(sx * .074, -.070, .060), (.012, .030, .016))], olho)
    pts, dirs = [], []      # juba nos ombros
    for i in range(44):
        t = rng.uniform(0, 2 * math.pi); e = V(math.cos(t), math.sin(t), 0)
        pts.append(V(0, .01, 1.40) + e * V(.17, .11, 0) + V(0, 0, rng.uniform(-.02, .05))); dirs.append(un(e + V(0, .25, .45)))
    k.peca("juba", mechas(rng, pts, dirs, .20, .046, V(0, .1, -.45), .22), [cab, pta], "spine_03")
    tiras = []              # manto de tiras de lona
    for i in range(13):
        x = np.interp(i, [0, 12], [-.20, .20]); L = rng.uniform(.50, .85)
        p = curva(V(x, .09 - abs(x) * .3, 1.36), V(x * 1.5, .30, 1.22 + rng.uniform(-.05, .10)), V(x * 2.0, .22 + L * .62, 1.28 - L * .9), 9)
        tiras.append((*tubo(p, [.040, .060, .058, .040, .006], 6, .28, eixo=(1, 0, .2)), i % 3))
    k.peca("manto", tiras, [lona, pano, ferr], "manto")
    p = curva(V(0, .10, pz), V(0, .48, pz - .22), V(0, .70, pz + .22), 11); r = lambda i: .052 * math.sin(math.pi * (i + 2.2) / 13.5)
    k.peca("cauda", [(*tubo([p[i], p[i] + (p[i + 1] - p[i]) * 1.15], [r(i), r(i) * .62 + .004], 7), i % 2) for i in range(10)], [aco, ferr], "cauda")
    VA.montar(k, aco, ferr, borr, osso, cinza, pano, lona)
k.salvar()
