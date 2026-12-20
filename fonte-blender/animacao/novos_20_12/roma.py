import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
k = Kit("roma", "thallow", "Thallow_Corpo"); k.lisa(4)
k.inflar({"upperarm": .030, "lowerarm": .022, "clavicle": .030, "spine_03": .026, "spine_02": .016, "spine_01": .016, "pelvis": .018, "thigh": .034, "calf": .024, "neck": .020, "hand": .008})
pele = k.mat("pele", (.42, .22, .13)); malha = k.mat("malha", (.06, .05, .08)); bro = k.mat("bronze", (.62, .34, .12)); ferro = k.mat("ferro", (.22, .24, .30))
rub = k.mat("crista", (.75, .04, .06)); luz = k.mat("nucleo", (.10, .95, .85), 3.0); cab = k.mat("cabelo", (.05, .03, .03)); cou = k.mat("couro", (.28, .07, .05))
pz = k.h("pelvis")[2]; tor = ["spine_01", "spine_02", "spine_03", "pelvis"]
k.pintar([malha, pele], lambda c, d: 1 if d in ("head", "neck_01") or d[:8] in ("upperarm", "clavicle") or (d[:5] == "thigh" and .56 < c[2] < .80) else 0)
# couraça segmentada
for i, z in enumerate((1.02, 1.075, 1.13)):
    k.casca("lorica%d" % i, lambda P, d, z=z: np.isin(d, tor) & (P[:, 2] > z) & (P[:, 2] < z + .050), .022 + .004 * i, bro if i % 2 else ferro)
k.casca("peitoral", lambda P, d: (np.isin(d, tor) | arm(d, "clavicle")) & (P[:, 2] > 1.185) & (P[:, 2] < 1.43) & (np.abs(P[:, 0]) < .19), .028, bro)
k.casca("gorjal", lambda P, d: (np.isin(d, ["spine_03", "neck_01"]) | arm(d, "clavicle")) & (P[:, 2] > 1.43) & (P[:, 2] < 1.50), .026, ferro)
ch = V(0, -.195, 1.30); k.peca("nucleo_a", anel(ch, (0, 1, .1), .052, .014, 6, 20), ferro, "spine_03"); k.peca("nucleo", elips(ch, (.040, .018, .040)), luz, "spine_03")
# gerador nas costas com dois escapes
k.peca("gerador", [caixa(V(0, .125, 1.31), (.105, .050, .100)), caixa(V(0, .175, 1.31), (.055, .020, .060))], ferro, "spine_03")
k.peca("escapes", [tubo([V(sx * .07, .15, 1.39), V(sx * .10, .20, 1.50), V(sx * .11, .25, 1.55)], [.026, .024, .032], 8) for sx in (1, -1)], bro, "spine_03")
k.peca("ger_luz", [caixa(V(-.108, .125, 1.31 + dz), (.006, .030, .010)) for dz in (-.05, -.01, .03)], luz, "spine_03")
# saiote de tiras com ponteira de metal
for i in range(16):
    t = 2 * math.pi * i / 16; e = V(math.cos(t) * .205, math.sin(t) * .160 - .015, 0); o = un(e); tg = un(np.cross(V(0, 0, 1), o))
    w = {"pelvis": .45, "thigh_" + ("l" if e[0] > 0 else "r"): .55}
    k.peca("tira%d" % i, caixa(V(e[0], e[1], pz - .075) + o * .020, (.034, .008, .105), (tg, o, un(V(0, 0, 1) - o * .18))), cou, w)
    k.peca("pont%d" % i, caixa(V(e[0], e[1], pz - .165) + o * .038, (.030, .011, .022), (tg, o, V(0, 0, 1))), bro, w)
k.peca("cinto", anel(V(0, -.015, pz + .035), (0, .05, 1), .205, .026, 8, 30, sy=.80, ref=(1, 0, 0)), ferro, "pelvis")
k.peca("fivela", caixa(V(0, -.195, pz + .035), (.045, .020, .036)), bro, "pelvis")
for s, sx in (("l", 1), ("r", -1)):
    # pernas: grevas com pistão e botas pesadas
    k.casca("greva" + s, lambda P, d, s=s: (d == "calf_" + s) & (P[:, 2] > .11) & (P[:, 2] < .42), lambda P: .022 + .016 * (P[:, 1] < -.03), ferro)
    kn = k.h("calf_" + s); b = k.t("calf_" + s); L = b - kn; pb = V(sx * .03, .105, 0)
    k.peca("joelho" + s, [elips(kn + V(0, -.070, .0), (.066, .042, .072)), caixa(kn + V(0, -.112, .0), (.020, .012, .050))], bro, "calf_" + s)
    k.peca("pistaoA" + s, tubo([kn + L * .18 + pb, kn + L * .60 + pb], .022, 8), bro, "calf_" + s)
    k.peca("pistaoB" + s, tubo([kn + L * .55 + pb, kn + L * .92 + pb * .7], .012, 6), ferro, "calf_" + s)
    k.casca("bota" + s, lambda P, d, s=s: np.isin(d, ["foot_" + s, "ball_" + s, "calf_" + s]) & (P[:, 2] < .13), lambda P: .024 + .008 * (P[:, 2] < .04), ferro)
    k.peca("bico" + s, elips(k.h("ball_" + s) + V(0, -.050, .030), (.068, .062, .046)), bro, "ball_" + s)
    # ombreiras em lâminas
    u = k.h("upperarm_" + s); r = 1.28 if s == "r" else 1.12
    k.peca("ombro" + s, [(*elips(u + V(sx * (.010 + .022 * i), 0, .040 - .050 * i), (.118 * r - .006 * i, .124 * r - .006 * i, .060)), i % 2) for i in range(3)], [bro, ferro], "upperarm_" + s)
    # manoplas mecânicas (a da frente é enorme)
    G = 1.62 if s == "r" else 1.28
    a, b = k.h("lowerarm_" + s), k.t("lowerarm_" + s); L = b - a; d_, e1, e2 = base3(L)
    k.peca("cano" + s, [(*tubo([a + L * .12, a + L * .30, a + L * .95], [.066 * G, .082 * G, .088 * G], 10), 0), (*anel(a + L * .20, d_, .078 * G, .014, 6, 18), 1), (*anel(a + L * .92, d_, .090 * G, .016, 6, 18), 1)], [ferro, bro], "lowerarm_" + s)
    k.peca("cano_luz" + s, anel(a + L * .56, d_, .088 * G, .011, 6, 18), luz, "lowerarm_" + s)
    for j, an in enumerate((.7, 2.6)):
        o = (e1 * math.cos(an) + e2 * math.sin(an)) * .100 * G
        k.peca("pist%s%d" % (s, j), tubo([a + L * .30 + o, a + L * .75 + o], .018 * G, 7), bro, "lowerarm_" + s)
    h0 = k.h("hand_" + s); hd = un(k.t("middle_01_" + s) - h0); up = un(V(0, 0, 1) - hd * hd[2]); la = np.cross(hd, up)
    k.peca("punho" + s, [(*caixa(h0 + hd * .070, (.062 * G, .075 * G, .058 * G), (la, hd, up)), 0)] +
           [(*caixa(h0 + hd * .135 * (1 + .12 * (G - 1)) + la * x * G + up * .012, (.0135 * G, .034 * G, .040 * G), (la, hd, up)), 1) for x in (-.045, -.015, .015, .045)], [ferro, bro], "hand_" + s)
    k.peca("punho_luz" + s, caixa(h0 + hd * .060 + up * .060 * G, (.026 * G, .034 * G, .006), (la, hd, up)), luz, "hand_" + s)
# cabeça: meio elmo com crista, rosto à mostra e trança
hc = V(0, -.052, 1.628)
for sx in (1, -1): k.peca("olho%d" % sx, elips(hc + V(sx * .030, -.098, -.004), (.013, .010, .008)), cab, "head")
k.casca("cabelo", lambda P, d: (d == "head") & ((P[:, 2] > 1.65) | ((P[:, 1] > -.05) & (P[:, 2] > 1.53))), .010, cab)
k.casca("elmo", lambda P, d: (d == "head") & ((P[:, 2] > 1.650) | ((P[:, 1] > -.02) & (P[:, 2] > 1.58))), .026, ferro)
k.peca("elmo_aba", anel(hc + V(0, .012, .045), (0, .30, 1), .100, .012, 6, 28, sx=.84, sy=1.10, ref=(1, 0, 0)), ferro, "head")
k.peca("elmo_face", [placa([hc + V(sx * .080, -.035, .035), hc + V(sx * .074, -.072, .020), hc + V(sx * .060, -.085, -.055), hc + V(sx * .070, -.040, -.075), hc + V(sx * .080, -.005, -.02)], .016) for sx in (1, -1)], bro, "head")
g = []
for t in np.linspace(-1.05, 1.8, 15):
    o = V(0, math.sin(t) * .105, math.cos(t) * .115); u = un(o)
    g.append(caixa(hc + V(0, .015, 0) + o + u * .105, (.017, .0125, .050 + .020 * (len(g) % 2)), (V(1, 0, 0), un(np.cross(u, V(1, 0, 0))), u), .75))
k.peca("crista", g, rub, "head")
k.peca("crista_b", tubo([hc + V(0, .015 + math.sin(t) * .140, math.cos(t) * .150) for t in np.linspace(-1.05, 1.8, 12)], .022, 6), bro, "head")
tr = curva(hc + V(-.02, .100, -.06), hc + V(-.05, .20, -.20), hc + V(-.06, .16, -.42), 8); w = {"head": .5, "spine_03": .5}
k.peca("tranca", [elips(p, (.026, .026, .032), None, 8, 6) for p in tr], cab, w); k.peca("tranca_p", elips(tr[-1] - V(0, 0, .04), (.022, .022, .026), None, 8, 6), bro, w)
k.salvar(1.08)
