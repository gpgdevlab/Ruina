"""VAELOR, o herdeiro da fenda: corpo de basalto rachado, ombro-cratera, elmo-bocarra e espada de energia."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
k = Kit("vaelor", "morrowen", "Morrowen_Corpo"); rng = np.random.default_rng(11); k.lisa(5)
k.inflar({"upperarm": .010, "lowerarm": .010, "clavicle": .016, "spine_03": .010, "thigh": .006, "calf": .006, "neck": .006, "spine_01": -.006})
bas = k.mat("basalto", (.06, .12, .15)); cro = k.mat("crosta", (.12, .18, .22)); lava = k.mat("lava", (1, .30, .16), 3.0)
pano = k.mat("pano", (.80, .72, .58)); vid = k.mat("vidro", (.10, .30, .28)); fum = k.mat("fumaca", (.45, .42, .52)); cou = k.mat("couro", (.30, .16, .10))
pz = k.h("pelvis")[2]
k.pintar([bas, cro], lambda c, d: int(math.sin(c[2] * 21 + c[0] * 13) * math.sin(c[1] * 24 + c[2] * 9) > .42 and d != "head"))
def risco(nome, pts, r, m, off):
    q = []
    for p in pts:
        i = k.kd.find(tuple(p))[1]; q.append(k.P[i] + k.N[i] * off)
    k.peca(nome, tubo(np.array(q), [r * .6, r * 1.1, r, r * .5], 5), m)
# fendas acesas: uma grande do peito ao flanco, outras curtas
risco("f1", [V(-.02, -.3, 1.50), V(-.07, -.3, 1.44), V(-.05, -.3, 1.39), V(-.12, -.3, 1.33), V(-.10, -.3, 1.26), V(-.15, -.25, 1.20)], .015, lava, .032)
risco("f2", [V(-.07, -.3, 1.44), V(-.13, -.3, 1.46), V(-.17, -.25, 1.43)], .011, lava, .032)
risco("f3", [V(-.05, .3, 1.50), V(-.09, .3, 1.42), V(-.05, .3, 1.35), V(-.10, .3, 1.26)], .012, lava, .032)
for s, sx in (("l", 1), ("r", -1)):
    for b, pts in (("upperarm_", ((.40, 0), (.55, .05), (.70, -.02), (.9, .04))), ("thigh_", ((.40, .06), (.52, -.05), (.64, .05), (.80, -.04))), ("calf_", ((.18, .04), (.32, -.04), (.50, .04)))):
        a, c = k.h(b + s), k.t(b + s); risco("v" + b + s, [a + (c - a) * q + V(sx * .3, o, 0) for q, o in pts], .011, lava, .004 if b[0] == "u" else .024)
    # punhos e canelas de crosta grossa, com a borda quebrada
    a, c = k.h("lowerarm_" + s), k.t("lowerarm_" + s); L = c - a; d, e1, e2 = base3(L)
    k.casca("braco" + s, lambda P, dd, s=s, a=a, d=d: (dd == "lowerarm_" + s) & ((P - a) @ d > .07 + .03 * np.sin(P[:, 2] * 90)), .022, cro)
    k.casca("canela" + s, lambda P, dd, s=s: (dd == "calf_" + s) & (P[:, 2] < .36 + .035 * np.sin(P[:, 1] * 70)), .024, cro)
    k.casca("coxote" + s, lambda P, dd, s=s: (dd == "thigh_" + s) & (P[:, 2] < .78 + .03 * np.sin(P[:, 1] * 60)) & (P[:, 2] > .55), .018, cro)
    k.casca("bota" + s, lambda P, dd, s=s: np.isin(dd, ["foot_" + s, "ball_" + s, "calf_" + s]) & (P[:, 2] < .12), .018, bas)
    k.peca("joelho" + s, elips(k.h("calf_" + s) + V(0, -.060, .01), (.056, .040, .070), None, 7, 5), cro, "calf_" + s)
# OMBRO-CRATERA (lado de perto) e ombro menor do outro lado
u = k.h("upperarm_r"); n = un(V(-.75, 0, .66))
g = [(*elips(u + V(-.01, 0, .02), (.120, .130, .100), None, 9, 6), 0), (*anel(u + n * .105, n, .062, .026, 5, 9), 0), (*elips(u + n * .100, (.050, .050, .030), base3(n)[1:] + (n,), 10, 6), 1)]
for i in range(5):
    t = 2 * math.pi * i / 5 + .3; _, a, b = base3(n); o = a * math.cos(t) + b * math.sin(t)
    g.append((*tubo([u + n * .09 + o * .085, u + n * .155 + o * .105, u + n * (.20 + .03 * (i % 2)) + o * .100], [.034, .022, .003], 5), 0))
k.peca("cratera", g, [cro, lava], "upperarm_r")
k.peca("ombro_l", elips(k.h("upperarm_l") + V(.012, 0, .025), (.098, .105, .075), None, 9, 6), cro, "upperarm_l")
# peitoral de placas rachadas
k.casca("peito_a", lambda P, d: (np.isin(d, ["spine_03", "spine_02"]) | arm(d, "clavicle")) & (P[:, 2] > 1.335 + .02 * np.sin(P[:, 0] * 50)) & (P[:, 2] < 1.53) & (P[:, 0] < -.035 + .02 * np.sin(P[:, 2] * 60)), .026, cro)
k.casca("peito_b", lambda P, d: (np.isin(d, ["spine_03", "spine_02"]) | arm(d, "clavicle")) & (P[:, 2] > 1.30 + .02 * np.sin(P[:, 0] * 50)) & (P[:, 2] < 1.53) & (P[:, 0] > .0 + .02 * np.sin(P[:, 2] * 60)), .030, cro)
k.casca("ventre", lambda P, d: np.isin(d, ["spine_01", "spine_02"]) & (P[:, 2] > 1.12) & (P[:, 2] < 1.24 + .015 * np.sin(P[:, 1] * 60)), .016, cro)
k.upd()
risco("f4", [V(-.3, -.06, 1.47), V(-.3, -.01, 1.41), V(-.3, -.07, 1.35), V(-.3, -.02, 1.28), V(-.3, -.06, 1.21)], .014, lava, .032)
# cinto de couro e tanga de pano claro, rasgada, frente e trás
k.casca("calcao", lambda P, d: ((d == "pelvis") | arm(d, "thigh")) & (P[:, 2] > pz - .20 + .02 * np.sin(P[:, 1] * 80)) & (P[:, 2] < pz + .03), .014, bas)
k.peca("cinto", anel(V(0, -.020, pz + .035), (0, .05, 1), .190, .024, 7, 28, sy=.84, ref=(1, 0, 0)), cro, "pelvis")
k.peca("fivela", elips(V(0, -.190, pz + .035), (.040, .022, .040), None, 6, 4), lava, "pelvis")
# cintura de pedra: placas curtas sobrepostas, sem pano
for i in range(9):
    t = 2 * math.pi * (i + .5) / 9; x, y = math.cos(t) * .190, math.sin(t) * .155 - .020; o = un(V(math.cos(t), math.sin(t), 0)); tg = np.cross(V(0, 0, 1), o); z = un(V(0, 0, 1) - o * .22); L = .15 + .04 * (i % 3)
    k.peca("placa%d" % i, placa([V(x, y, pz + .03) + o * .012 + tg * p - z * q * L for p, q in ((-.058, 0), (.058, 0), (.066, .62), (.020, 1.0), (-.030, .84), (-.066, .70))], .030), cro if i % 2 else bas, {"pelvis": .5, "thigh_" + ("l" if x > 0 else "r"): .5})
k.peca("gola", [(*tubo([V(math.cos(t) * .100, math.sin(t) * .095 - .010, 1.555), V(math.cos(t) * .145, math.sin(t) * .135 - .010, 1.590 + .02 * (i % 2)), V(math.cos(t) * .165, math.sin(t) * .155 - .010, 1.635 + .03 * (i % 2))], [.040, .034, .006], 5), i % 2) for i, t in enumerate(np.radians(np.linspace(-35, 215, 9)))], [cro, bas], "spine_03")
# CABEÇA: rosto à mostra, coroa de lascas de basalto para trás, rachadura no rosto e olho que solta fumaça
hc = V(0, -.065, 1.765)
# ELMO-BOCARRA: bloco de basalto que engoliu o rosto; topo quebrado em cratera, testa pesada, um olho só e bocarra de dentes de vidro
k.casca("elmo", lambda P, d: (d == "head") & (P[:, 2] > 1.625), .030, bas)
k.peca("cranio", [elips(hc + V(0, .010, .045), (.120, .142, .088), None, 9, 6), elips(hc + V(0, .075, -.030), (.104, .092, .090), None, 8, 6)], bas, "head")
k.peca("testa", caixa(hc + V(0, -.120, .040), (.108, .066, .026), (V(1, 0, 0), un(V(0, 1, .50)), un(V(0, -.50, 1))), .7), cro, "head")
k.peca("cratera_l", elips(hc + V(0, .020, .118), (.074, .090, .040), None, 10, 6), lava, "head")
k.peca("cratera_b", [elips(hc + V(math.sin(t) * .090, .020 + math.cos(t) * .108, .108 + .008 * (i % 3)), (.034, .036, .026), None, 6, 4) for i, t in enumerate(np.linspace(0, 2 * math.pi, 12)[:-1])], cro, "head")
k.peca("goela", elips(hc + V(0, -.110, -.070), (.090, .082, .062), None, 12, 8), lava, "head")
k.peca("olho", tubo([hc + V(-.112, -.070, .022), hc + V(-.104, -.120, .004), hc + V(-.076, -.165, -.010)], [.008, .016, .006], 6), lava, "head")
k.peca("queixo", [caixa(hc + V(0, -.125, -.158), (.086, .092, .026), (V(1, 0, 0), un(V(0, 1, .20)), un(V(0, -.20, 1))), .65)] +
       [tubo([hc + V(sx * .104, .030, -.020), hc + V(sx * .110, .000, -.100), hc + V(sx * .080, -.110, -.155)], [.036, .042, .028], 6) for sx in (1, -1)], cro, "head")
g = []      # poucos dentes, grandes, de pedra escura contra a lava: presas de cima compridas, as de baixo no vão
for t, L in ((-112, .060), (-66, .098), (-20, .062), (20, .062), (66, .098), (112, .060)):
    t = math.radians(t); x, y = math.sin(t) * .108, -.102 - math.cos(t) * .100; g.append(tubo([hc + V(x, y, -.004), hc + V(x * .98, y, -.004 - L)], [.029, .003], 4))
for t, L in ((-89, .058), (-43, .070), (0, .050), (43, .070), (89, .058)):
    t = math.radians(t); x, y = math.sin(t) * .106, -.106 - math.cos(t) * .098; g.append(tubo([hc + V(x, y, -.146), hc + V(x * .98, y, -.146 + L)], [.025, .003], 4))
k.peca("dentes", g, bas, "head")
# ESPADA DE ENERGIA: labareda larga que sai de uma guarda de basalto rachado; borda ondulada, miolo claro, ponta em duas línguas, fagulhas soltas
ene = k.mat("energia", (1, .80, .40), 3.0)
h0 = k.h("hand_r"); hd = un(k.t("middle_01_r") - h0); up = un(V(0, 0, 1) - hd * hd[2]); la = np.cross(hd, up)
c0 = h0 + hd * .085; ei = un(up + hd * .30); gu = un(hd - ei * np.dot(hd, ei))      # ei = comprimento da lâmina, gu = lado do gume
# osso só da chama, preso à mão: é ele que estica e tremula (golpes_vaelor.depois)
bpy.context.view_layer.objects.active = k.arm; bpy.ops.object.mode_set(mode="EDIT"); eb = k.arm.data.edit_bones.new("chama")
eb.head = tuple(c0 + ei * .10); eb.tail = tuple(c0 + ei * .50); eb.parent = k.arm.data.edit_bones["hand_r"]; eb.use_deform = True; bpy.ops.object.mode_set(mode="OBJECT")
def liga(S, m): return np.array(S).reshape(-1, 3), [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(S) - 1) for j in range(m)] + [tuple(range(m))[::-1], tuple((len(S) - 1) * m + j for j in range(m))]
def lingua(z0, z1, L, x0, x1, esp, fase, on):
    S = []
    for i in range(17):
        q = i / 16; z = z0 + (z1 - z0) * q; c = c0 + ei * z + gu * (x0 + (x1 - x0) * q ** 2 + on * math.sin(q * 9 + fase) * q)
        b = L * (.62 + .60 * math.sin(math.pi * min(1, q * 1.15)) ** .8) * (1 - q ** 5) + .003; o = 1 + .20 * math.sin(q * 21 + fase)
        S.append([c + gu * b * o, c + la * esp, c - gu * b * (2 - o), c - la * esp])
    return liga(S, 4)
k.peca("gume", [lingua(.12, .90, .070, 0, .030, .014, 0, .014), lingua(.52, .80, .042, -.040, -.115, .012, 2, .010)], lava, "chama")
k.peca("lamina", [lingua(.12, .76, .034, 0, .018, .030, 0, .014), lingua(.54, .70, .015, -.046, -.080, .026, 2, .006)], ene, "chama")
k.peca("fagulhas", [(*elips(c0 + ei * z + gu * x, (.010, .010, .020), (gu, la, ei), 5, 4), 0) for z, x in ((.98, .055), (.90, -.105), (.60, .125), (.36, -.115))], lava, "chama")
g = [(*tubo([c0 - ei * .15, c0 + ei * .09], .021, 7), 0), (*elips(c0 - ei * .165, (.036, .036, .034), None, 6, 4), 1)]
for sg in (1, -1):      # guarda: duas garras de basalto que seguram o fogo
    g.append((*tubo([c0 + ei * .085, c0 + ei * .100 + gu * sg * .070, c0 + ei * .165 + gu * sg * .112, c0 + ei * .235 + gu * sg * .092], [.032, .032, .022, .003], 5), 1))
k.peca("cabo", g, [cou, cro], "hand_r"); k.peca("cristal", [(*elips(c0 + ei * .115, (.030, .040, .034), (gu, la, ei), 6, 4), 0)], lava, "hand_r")
k.salvar(.97)
