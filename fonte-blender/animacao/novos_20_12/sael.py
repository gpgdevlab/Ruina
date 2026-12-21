"""SAEL VARENNE, a vigia da neve: uniforme branco colado com verde-água e latão, rabo de cavalo loiro, lente num olho, cachecol, pistola de cristal e faca."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
from varenne import *
k = Kit("sael", "iskra", "Body"); k.lisa(3)
k.inflar({"thigh": .006, "calf": .004})
pele = k.mat("pele", (.86, .62, .50)); lin = k.mat("linho", (.62, .64, .70)); la_ = k.mat("la", (.92, .92, .95)); agua = k.mat("agua", (.10, .55, .50)); cou = k.mat("couro", (.34, .36, .46))
lat = k.mat("latao", (.75, .55, .22)); aco = k.mat("aco", (.55, .60, .68)); cri = k.mat("cristal", (.30, 1.0, .85), 3.0); cab = k.mat("cabelo", (.90, .74, .36)); esc = k.mat("escuro", (.05, .06, .09))
pz, cola = uniforme(k, pele, la_, agua, lat, cou)
# coldre na coxa de perto e dois frascos de cristal no cinto
a, c = k.h("thigh_r"), k.t("thigh_r"); L = c - a; o = a + L * .42 + V(-.088, -.010, 0)
k.peca("coldre", [(*caixa(o, (.020, .036, .070)), 0), (*anel(a + L * .34, L, .088, .009, 5, 18), 0), (*anel(a + L * .54, L, .080, .009, 5, 18), 0)], [cou], "thigh_r")
# cachecol: volta no pescoço e duas pontas compridas para trás
k.peca("cachecol", [anel(V(0, -.015, z), (0, -.15, 1), r, .020, 7, 22, ref=(1, 0, 0)) for z, r in ((1.440, .100), (1.468, .098))], agua, "spine_03")
for i, (x, z, L) in enumerate(((-.06, .92, 0),)):
    q = curva(V(x * .6, .08, 1.45), V(x, .34, 1.40), V(x * 1.4, .36 + .04 * i, z), 10); k.peca("ponta%d" % i, tubo(q, [.022, .032, .040], 8, .28, (1, 0, 0)), agua, {"spine_03": .8, "spine_01": .2})
    k.peca("pontab%d" % i, tubo([q[-2] * .3 + q[-1] * .7, q[-1] - V(0, 0, .02)], .044, 8, .32, (1, 0, 0)), la_, {"spine_03": .8, "spine_01": .2})
# PISTOLA de latão e cristal na mão de perto: cano grosso, tambor de cristal e boca em sino
def mao(s):
    h0 = k.h("hand_" + s); hd = un(k.t("middle_01_" + s) - h0); up = un(V(0, 0, 1) - hd * hd[2]); return h0 + hd * .080, hd, up, np.cross(hd, up)
p, hd, up, la = mao("r"); Q = lambda a, b: p + hd * a + up * b
k.peca("pistola", [(*tubo([Q(.0, -.055), Q(.0, .055)], .021, 7), 2), (*tubo([Q(-.040, .080), Q(.150, .080)], .030, 8), 0), (*tubo([Q(.150, .080), Q(.255, .080), Q(.295, .080)], [.020, .021, .036], 9), 0), (*tubo([Q(-.040, .082), Q(-.075, .055)], [.028, .014], 6), 1),
                   (*anel(Q(.045, .028), la, .028, .006, 4, 10), 0)] + [(*anel(Q(x, .080), hd, .034, .008, 5, 12), 1) for x in (.0, .110, .200)], [lat, aco, cou], "hand_r")
k.peca("pist_c", [elips(Q(.055, .118), (.046, .024, .026), (hd, la, up), 8, 6), elips(Q(.290, .080), (.010, .024, .024), (hd, la, up), 8, 4)], cri, "hand_r")
# FACA curta na outra mão
p, hd, up, la = mao("l"); Q = lambda a, b: p + hd * a + up * b
k.peca("faca", [(*tubo([Q(0, -.065), Q(0, .055)], .018, 6), 1), (*caixa(Q(0, .062), (.040, .014, .009), (hd, la, up)), 2), (*placa([Q(-.020, .065), Q(.022, .065), Q(.026, .200), Q(.000, .300), Q(-.018, .215)], .012), 0)], [aco, cou, lat], "hand_l")
# CABEÇA: capuz fundo, franja loira e lente num olho só (o de longe)
hc = V(0, -.045, 1.590)
olhos(k, hc, k.mat("olho", (.95, .95, .95)), k.mat("iris", (.1, .5, .3)), esc, cab)
cabeleira(k, cab, .014)
k.peca("franja", [tubo(curva(hc + V(.030, -.070, .108), hc + V(-.03 - .02 * i, -.138 + .014 * i, .118 - .012 * i), hc + V(-.086, -.070 + .024 * i, .028 - .022 * i), 7), [.020, .023, .006], 6) for i in range(4)] +
       [tubo(curva(hc + V(.076, -.070, .060), hc + V(.100, -.095, .0), hc + V(.076, -.095, -.075), 7), [.016, .020, .005], 6)], cab, "head")
# rabo de cavalo alto, loiro, bem visível de lado
w = {"head": .6, "spine_03": .4}; r0 = hc + V(0, .090, .085)
k.peca("rabo", [tubo(curva(r0, r0 + V(x * .5, .17, .10), r0 + V(x, .20 + dy, -.34 + dz), 11), [.034, .050, .046, .008], 8) for x, dy, dz in ((-.035, .0, 0), (.030, .03, .04), (.0, -.05, .06))], cab, w)
k.peca("presilha", anel(r0 + V(0, .012, .006), (0, 1, .55), .036, .013, 6, 14), agua, "head")
i = k.kd.find(tuple(hc + V(.040, -.13, .004)))[1]; o = k.P[i] + V(.004, -.012, 0); nn = un(V(.45, -1, 0))
k.peca("lente", [(*tubo([o - nn * .010, o + nn * .010], .025, 12), 0), (*anel(o + nn * .010, nn, .026, .008, 5, 14), 0)], [lat], "head"); k.peca("lente_c", elips(o + nn * .012, (.020, .020, .010), base3(nn)[1:] + (nn,), 10, 5), cri, "head")
k.salvar(1.03)
