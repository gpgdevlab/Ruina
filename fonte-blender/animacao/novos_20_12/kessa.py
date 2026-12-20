"""KESSA DUROTH, caçadora de runas: elmo de navegadora com aro de astrolábio, fechado, capa curta de couro e carretel de corrente no braço."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
k = Kit("kessa", "thallow", "Thallow_Corpo"); k.lisa(4)
k.inflar({"thigh": .008, "calf": .004, "upperarm": .004})
pele = k.mat("pele", (.36, .19, .11)); cal = k.mat("calca", (.62, .42, .16)); tun = k.mat("tunica", (.14, .12, .20)); pon = k.mat("capa", (.30, .16, .09)); fra = k.mat("franja", (.86, .74, .52))
cob = k.mat("cobre", (.70, .36, .18)); aco = k.mat("aco", (.45, .48, .55)); esc = k.mat("ferro", (.20, .20, .26)); cou = k.mat("couro", (.26, .14, .09)); runa = k.mat("runa", (.20, .55, 1.0), 3.0); cab = k.mat("cabelo", (.88, .84, .78)); ped = k.mat("pedra", (.34, .34, .42))
pz = k.h("pelvis")[2]
def cor(c, d):
    if d in ("head", "neck_01") or d[:4] in ("hand", "inde", "midd", "ring", "pink", "thum"): return 0
    if d[:5] == "thigh" or d == "pelvis" or (d[:4] == "calf"): return 1
    return 2
k.pintar([pele, cal, tun], cor)
k.casca("calcao", lambda P, d: ((d == "pelvis") | arm(d, "thigh")) & (P[:, 2] < pz + .03), lambda P: .016 + .020 * np.exp(-((P[:, 2] - .62) / .10) ** 2), cal)
# armadura de metal fosco com runas
ch = lambda P, d: np.isin(d, ["spine_01", "spine_02", "spine_03"]) | arm(d, "clavicle")
k.casca("peitoral", lambda P, d: ch(P, d) & (P[:, 2] > 1.175) & (P[:, 2] < 1.43), .028, aco)
k.casca("ventre", lambda P, d: ch(P, d) & (P[:, 2] > 1.06) & (P[:, 2] < 1.155), .020, aco)
def cola(p, off):
    i = k.kd.find(tuple(p))[1]; return k.P[i] + k.N[i] * off
def runa_em(nome, pts, off, r=.009): k.peca(nome, tubo(np.array([cola(p, off) for p in pts]), r, 4), runa)
runa_em("rp1", [V(-.10, -.3, 1.39), V(-.06, -.3, 1.33), V(-.11, -.3, 1.27), V(-.07, -.3, 1.21)], .034)
runa_em("rp2", [V(-.3, -.05, 1.36), V(-.3, .0, 1.31), V(-.3, -.05, 1.26)], .034)
runa_em("rp3", [V(.10, -.3, 1.39), V(.06, -.3, 1.33), V(.11, -.3, 1.27)], .034)
for s, sx in (("l", 1), ("r", -1)):
    u = k.h("upperarm_" + s)
    k.peca("ombro" + s, [elips(u + V(sx * (.008 + .020 * i), 0, .030 - .045 * i), (.092 - .006 * i, .098 - .006 * i, .052)) for i in range(2)], aco, "upperarm_" + s)
    k.peca("ombro_r" + s, tubo([u + V(sx * .098, -.030, .050), u + V(sx * .110, .0, .015), u + V(sx * .098, .030, .050)], .010, 4), runa, "upperarm_" + s)
    k.casca("coxote" + s, lambda P, d, s=s: (d == "thigh_" + s) & (P[:, 2] > .52) & (P[:, 2] < .74), .034, aco)
    runa_em("rc" + s, [V(sx * .4, -.01 + o, z) for o, z in ((-.03, .70), (.03, .65), (-.03, .60), (.02, .56))], .042)
# capa curta de couro: só nas costas, presa nos dois ombros, barra rasgada
n, m = 17, 9; A = []
for j in range(m):
    q = j / (m - 1)
    for i in range(n):
        t = math.radians(-12 + 204 * i / (n - 1)); x, y = math.cos(t), math.sin(t); r = np.interp(q, [0, .2, 1], [.115, .205, .250]) * (1 + .05 * q * math.sin(t * 9))
        A.append(V(x * r, -.005 + y * np.interp(q, [0, .2, 1], [.085, .140, .265]) * (1 + .05 * q * math.sin(t * 9)), 1.465 - q * .47 - (.05 if q == 1 and i % 3 == 0 else 0)))
A = np.array(A); e = A - V(0, .02, 0); e[:, 2] = 0; e /= np.linalg.norm(e, axis=1)[:, None]; B_ = A - e * .012
G = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]; o = n * m
F_ = [f[::-1] for f in G] + [tuple(x + o for x in f) for f in G]
bd = [j * n for j in range(m)] + [(m - 1) * n + i for i in range(1, n)] + [j * n + n - 1 for j in range(m - 2, -1, -1)] + list(range(n - 2, 0, -1))
F_ += [(a, b, b + o, a + o) for a, b in zip(bd, bd[1:] + bd[:1])]
k.peca("capa", (np.vstack([A, B_]), F_), pon, {"spine_03": .8, "spine_02": .2})
k.peca("gola", anel(V(0, -.010, 1.475), (0, -.15, 1), .096, .030, 7, 22, ref=(1, 0, 0)), pon, "spine_03")
k.peca("broche", [elips(V(sx * .115, -.115, 1.425), (.026, .020, .026), None, 8, 6) for sx in (1, -1)], cob, "spine_03")
# cinto com tabuletas de runa
k.peca("cinto", anel(V(0, -.015, pz + .02), (0, .05, 1), .186, .022, 7, 26, sy=.82, ref=(1, 0, 0)), cou, "pelvis")
for i, (x, y) in enumerate(((-.19, -.06), (-.19, .06), (.19, 0))):
    o = un(V(x, y, 0)); tg = np.cross(V(0, 0, 1), o); c = V(x, y, pz - .085 - .02 * (i % 2)); w = {"pelvis": .55, "thigh_" + ("l" if x > 0 else "r"): .45}
    k.peca("tab%d" % i, caixa(c, (.042, .013, .060), (tg, o, V(0, 0, 1))), ped, w); k.peca("tabr%d" % i, [tubo([c + o * .017 + tg * a + V(0, 0, b) for a, b in ((-.018, .030), (.016, .006), (-.012, -.030))], .008, 4)], runa, w)
for s, sx in (("l", 1), ("r", -1)):
    k.casca("bota" + s, lambda P, d, s=s: np.isin(d, ["foot_" + s, "ball_" + s, "calf_" + s]) & (P[:, 2] < .40), lambda P: .018 + .010 * (P[:, 2] < .035), cou)
    a, c = k.h("calf_" + s), k.t("calf_" + s); L = c - a
    k.peca("dobra" + s, anel(a + L * .16 + V(0, .012, 0), un(L), .076, .020, 7, 20), fra, "calf_" + s)
    k.peca("placa_p" + s, placa([a + L * q + V(sx * o, -.085, 0) for q, o in ((.22, -.032), (.22, .032), (.55, .030), (.70, 0), (.55, -.030))], .022), cob, "calf_" + s)
    k.casca("manga" + s, lambda P, d, s=s: np.isin(d, ["upperarm_" + s, "lowerarm_" + s]), .010, tun)
a, c = k.h("lowerarm_l"), k.t("lowerarm_l"); k.peca("braca_l", tubo([a + (c - a) * .35, a + (c - a) * .95], [.052, .046], 8), cou, "lowerarm_l")
# MANOPLA-CARRETEL no braço de perto: tambor de corrente atravessado e ponteira
a, c = k.h("lowerarm_r"), k.t("lowerarm_r"); L = c - a; d_, e1, e2 = base3(L); la = un(np.cross(d_, V(0, 0, 1))); la = la if la[0] < 0 else -la; cm = un(np.cross(la, d_)); cm = cm if cm[2] > 0 else -cm
k.peca("manopla", tubo([a + L * .08, a + L * .35, a + L * 1.0], [.060, .078, .070], 9), aco, "lowerarm_r")
p = a + L * .42 + cm * .055
k.peca("tambor", [(*tubo([p - la * .085, p - la * .070], .098, 14), 0), (*tubo([p + la * .070, p + la * .085], .098, 14), 0), (*tubo([p - la * .070, p + la * .070], .068, 12), 1)] + [(*anel(p + la * x, la, .074, .014, 5, 16), 1) for x in (-.045, -.015, .015, .045)], [cob, esc], "lowerarm_r")
k.peca("tambor_r", [anel(p + la * .090, la, .058, .012, 5, 14), tubo([p + la * .092 - cm * .030, p + la * .092 + cm * .030], .010, 4), tubo([p + la * .092 + cm * .005, p + la * .092 + cm * .028 + d_ * .026], .009, 4)], runa, "lowerarm_r")
h0 = k.h("hand_r"); hd = un(k.t("middle_01_r") - h0); up = un(V(0, 0, 1) - hd * hd[2])
k.peca("luva", caixa(h0 + hd * .050 + up * .030, (.046, .058, .020), (np.cross(hd, up), hd, up)), cob, "hand_r")
q = curva(p + cm * .07 + d_ * .03, h0 + up * .13, h0 + hd * .10 + up * .075, 6)
k.peca("corrente", [elips(x, (.020, .012, .015) if i % 2 else (.012, .020, .015), None, 6, 4) for i, x in enumerate(q)], esc, "lowerarm_r")
k.peca("gancho", [(*tubo([q[-1], q[-1] + hd * .07 + up * .01], [.024, .012], 5), 0), (*tubo([q[-1] + hd * .03, q[-1] + hd * .05 + up * .055, q[-1] + hd * .005 + up * .075], [.014, .012, .003], 5), 0)], [cob], "hand_r")
# CABEÇA: elmo de navegadora: casco liso em gota puxado para trás, aba curta no pescoço, aro de astrolábio inclinado e runa em espiral
hc = V(0, -.052, 1.628)
k.peca("casco", [elips(hc + V(0, .002, .018), (.118, .142, .132), None, 18, 12), tubo([hc + V(0, .060, .085), hc + V(0, .140, .110), hc + V(0, .225, .085)], [.085, .052, .006], 10)], aco, "head")
k.peca("rosto", tubo([hc + V(0, -.080, .060), hc + V(0, -.098, -.020), hc + V(0, -.082, -.105)], [.070, .078, .050], 10, .70, (1, 0, 0)), aco, "head")
k.peca("aba", [anel(hc + V(0, .010, -.092), (0, .18, 1), .112, .016, 6, 22, sy=1.05, ref=(1, 0, 0)), tubo([hc + V(0, -.110, -.095), hc + V(0, -.140, -.120)], [.030, .020], 6)], cob, "head")
nA = un(V(1, .10, -.22)); cA = hc + V(0, .045, .030); rA = .205; aR = un(np.cross(nA, V(0, 0, 1))); bR = np.cross(nA, aR)
k.peca("aro", anel(cA, nA, rA, .0125, 6, 34, ref=aR), cob, "head")      # aro de astrolábio: círculo inteiro em volta da cabeça, visto de perfil
k.peca("aro_h", [tubo([cA + (aR * math.cos(t) + bR * math.sin(t)) * .125, cA + (aR * math.cos(t) + bR * math.sin(t)) * rA], .011, 5) for t in np.radians((35, 155, 270))], cob, "head")
k.peca("aro_r", [elips(cA + (aR * math.cos(t) + bR * math.sin(t)) * rA, (.024, .024, .024), None, 6, 4) for t in np.radians((35, 155, 270))], runa, "head")
for sx in (1, -1):      # runa na lateral: meia-lua aberta, um traço só
    q = []
    for an in np.radians(np.linspace(40, 320, 14)):
        y, z = -.035 + .058 * math.cos(an), .012 + .058 * math.sin(an)
        q.append(hc + V(sx * (.118 * math.sqrt(max(.05, 1 - (y / .142) ** 2 - ((z - .018) / .132) ** 2)) + .004), y, z))
    k.peca("runa_l%d" % sx, tubo(np.array(q), .0095, 4), runa, "head")
tr = curva(hc + V(-.03, .100, -.05), hc + V(-.07, .22, -.16), hc + V(-.08, .24, -.40), 9); w = {"head": .5, "spine_03": .5}
k.peca("tranca", [elips(x, (.027, .027, .033), None, 8, 6) for x in tr], cab, w); k.peca("tranca_p", elips(tr[-1] - V(0, 0, .045), (.020, .020, .028), None, 8, 6), runa, w)
k.salvar(1.02)
