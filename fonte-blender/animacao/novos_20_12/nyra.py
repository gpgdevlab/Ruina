"""NYRA VARENNE, a condutora: uniforme preto colado com petróleo e cobre, trança ruiva comprida, bobinas nos braços e bastões de relâmpago."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
from varenne import *
k = Kit("nyra", "iskra", "Body"); k.lisa(3)
k.inflar({"thigh": .006, "calf": .004, "upperarm": .004})
pele = k.mat("pele", (.80, .52, .40)); cas = k.mat("casaca", (.05, .26, .30)); fo = k.mat("forro", (.55, .30, .12)); cal = k.mat("calca", (.16, .12, .18))
cob = k.mat("cobre", (.70, .36, .18)); cou = k.mat("couro", (.24, .13, .10)); cab = k.mat("cabelo", (.62, .14, .06)); raio = k.mat("raio", (.95, .95, .25), 3.0); vid = k.mat("escuro", (.05, .06, .09))
mal = k.mat("malha", (.05, .06, .09))
pz, cola = uniforme(k, pele, mal, cas, cob, cou)
for s, sx in (("l", 1), ("r", -1)):
    a, c = k.h("lowerarm_" + s), k.t("lowerarm_" + s); L = c - a       # bobina enrolada no antebraço
    k.peca("bobina" + s, [anel(a + L * q, L, .058 - .010 * q, .0105, 5, 14) for q in np.linspace(.28, .92, 6)], cob, "lowerarm_" + s)
    k.peca("bobina_r" + s, [anel(a + L * q, L, .050, .008, 4, 12) for q in (.42, .68)], raio, "lowerarm_" + s)
    # bastão curto: cabo de couro, haste, anéis de bobina e bulbo aceso
    h0 = k.h("hand_" + s); hd = un(k.t("middle_01_" + s) - h0); up = un(V(0, 0, 1) - hd * hd[2]); p = h0 + hd * .080; up = un(up + hd * .75)
    B0 = lambda z: p + up * z
    k.peca("bast_" + s, [(*tubo([B0(-.13), B0(.44)], .0165, 7), 0), (*tubo([B0(-.09), B0(.09)], .022, 7), 1), (*elips(B0(-.14), (.026, .026, .026), None, 7, 5), 0)] +
           [(*anel(B0(z), up, .030, .0095, 5, 12), 0) for z in np.linspace(.18, .38, 6)], [cob, cou], "hand_" + s)
    k.peca("bulbo_" + s, [elips(B0(.465), (.034, .034, .034), None, 8, 6)] + [anel(B0(z), up, .021, .008, 4, 8) for z in (.20, .28, .36)], raio, "hand_" + s)
# CABEÇA
hc = V(0, -.045, 1.590)
olhos(k, hc, k.mat("olho", (.95, .95, .95)), k.mat("iris", (.1, .5, .3)), vid, cab)
cabeleira(k, cab, .018)
R = np.random.default_rng(4)
k.peca("franja", [tubo(curva(hc + V(.045, -.075, .108), hc + V(-.02 - .02 * i, -.140 + .012 * i, .125 - .012 * i), hc + V(-.088, -.075 + .022 * i, .040 - .030 * i), 7), [.020, .024, .006], 6) for i in range(4)], cab, "head")
tr_ = curva(hc + V(0, .085, .050), hc + V(-.05, .30, -.05), hc + V(-.11, .27, -.50), 13); w = {"head": .5, "spine_03": .5}
k.peca("tranca", [elips(x + V(.010 * (-1) ** i, 0, 0), (.038 - .0012 * i, .036 - .001 * i, .036), None, 8, 6) for i, x in enumerate(tr_)], cab, w)
k.peca("tranca_a", [anel(x, tr_[-1] - tr_[-3], .031, .010, 5, 12) for x in (tr_[-1], tr_[-2], tr_[2])], cob, w)
k.peca("tranca_p", tubo([tr_[-1], tr_[-1] - V(0, -.01, .10)], [.030, .004], 6), cab, w)
k.salvar(1.03)
