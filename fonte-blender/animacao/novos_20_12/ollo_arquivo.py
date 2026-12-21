"""OLLO, o Arquivo: molusco numa concha de gavetas, sobre um banquinho. Um osso por parte (animado em ollo_anim.py)."""
import sys; sys.path.insert(0, r"C:\home\claude\v4\novos")
from kit import *
from varko_armas import ossos
k = Kit("ollo", "iskra", "Body"); k.body.hide_render = True; k.pintar([k.mat("base", (.5, .5, .5))], lambda c, d: 0); Z = V(0, 0, 1)
OSSO = lambda n: ("o_" + n if n[:4] in ("tent",) else "o_g" + n[3:] if n[:3] == "gav" else "o_g" + n[3:] if n[:3] in ("pux", "luz", "fio") and n[3:].isdigit() else "o_a" + n[5:] if n[:5] == "perna" else
                  "o_b" + n[2:] if n[:2] == "pe" else "o_a" + n[6:] if n[:6] == "joelho" else "o_olho" if n in ("lente", "olho") else "o_pup" if n == "pupila" else "o_palp" if n == "palp" else "o_ficha" if n[:5] == "ficha" else "o_corpo")
C_ = (0, .08, .95); NO = ["corpo", "olho", "pup", "palp", "ficha"] + ["g%d" % i for i in range(6)] + ["a%d" % i for i in range(4)] + ["b%d" % i for i in range(4)] + ["tent%d" % i for i in range(4)]
ossos(k.arm, [("o_" + n, C_, (C_[0], C_[1], C_[2] + .1), None) for n in NO])
for n in NO: k.idx("o_" + n)
def P(n, g, m):
    if n == "corpo":      # o pescoço dobra: a base é da concha, a ponta é do olho
        VV, FF = g; o = k.peca(n, g, m, "o_corpo"); a, b = o.vertex_groups["o_corpo"], o.vertex_groups["o_olho"]; ult = len(VV) // 12 - 1
        for i in range(len(VV)): w = min(1, (i // 12) / ult) ** 1.5; a.add([i], 1 - w, "REPLACE"); b.add([i], w, "REPLACE")
        return
    k.peca(n, g, m, OSSO(n))
con = k.mat("concha", (.25, .42, .40)); fr = k.mat("frente", (.62, .42, .24)); lat = k.mat("latao", (.8, .58, .22)); mol = k.mat("mole", (.72, .40, .62)); esc = k.mat("escuro", (.05, .05, .08)); pap = k.mat("papel", (.92, .88, .76)); bra = k.mat("olho", (.95, .95, .95)); luzg = k.mat("lembranca", (.4, 1, .85), 3.0)
n = V(-1, 0, 0); a = V(0, -1, 0); c = V(0, .08, .97)
th = np.linspace(-.5, 4.3 * math.pi, 60); rr = .040 * np.exp(.142 * th); esp = rr * .285 + .010
S_ = [c + (a * math.cos(-t - .4) + Z * math.sin(-t - .4)) * r + n * (.03 * (1 - r / rr[-1])) for t, r in zip(th, rr)]
P("concha", tubo(S_, esp, 12, 1.0, eixo=n), con)
for i, j in enumerate(range(33, 57, 4)):      # gavetas na volta de fora
    p = S_[j]; tg = un(S_[j + 1] - S_[j - 1]); ra = np.cross(tg, n); e = esp[j]; ab = (0, .09, 0, .0, .11, 0)[i]; d = V(e * .40 + .012, e * .58, .04); q = p + n * (e * .86 + ab)
    P("gav%d" % i, [(*caixa(q - n * .03, (d[0], d[1], .05 + ab * .5), (tg, ra, n), .9), 0)], fr); P("pux%d" % i, elips(q + n * .030, (.016, .016, .016), None, 8, 5), lat)
    if ab > .04: P("luz%d" % i, elips(q - n * .02 + ra * d[1] * (1 if ra[2] > 0 else -1) * 1.0, (d[0] * .8, .020, .05), (tg, ra, n), 8, 5), luzg); P("fio%d" % i, tubo(curva(q + Z * .06, q + Z * .16 + a * .05, q + Z * .24 - a * .03, 8), [.014, .010, .003], 5), luzg)
b = S_[-1]; f = un(a * .9 + Z * .25)          # o morador sai pela boca da concha
P("corpo", tubo(curva(b, b + a * .12 + Z * .02, b + a * .20 + Z * .22, 9), [.085, .080, .062, .054], 12), mol); h = b + a * .21 + Z * .27
P("lente", [anel(h, un(V(-.72, -.70, 0)), .092, .020, 7, 22)], lat); P("olho", elips(h, (.082,) * 3, None, 16, 10), bra); P("pupila", elips(h + un(V(-.72, -.70, 0)) * .062, (.040, .040, .044), None, 10, 7), esc); P("palp", elips(h + Z * .038, (.092, .092, .058), None, 14, 8), mol)
for i, (y, z) in enumerate(((.10, -.02), (.16, -.10), (.05, -.14), (.13, .05))): p = b + a * (.06 + y * .5) + Z * z * .5 + n * .05; P("tent%d" % i, tubo(curva(p, p + a * .16 - Z * .10 + n * .05 * i, p + a * (.20 + .05 * i) + Z * (.02 + .09 * (i == 1)), 10), [.030, .022, .010], 7), mol)
P("ficha", [placa([b + a * (.38 + x) + n * .12 + Z * (z + .06) for x, z in ((-.05, -.06), (.05, -.05), (.05, .08), (-.05, .07))], .012)], pap); P("ficha_l", [tubo([b + a * .35 + n * .132 + Z * z, b + a * .41 + n * .132 + Z * z], .006, 4) for z in (.04, .075, .105)], esc)
P("sela", caixa(V(0, .06, .655), (.10, .20, .035)), fr); P("sela_l", caixa(V(0, .06, .625), (.11, .215, .012)), lat)
for i, (y, x) in enumerate(((-.30, -.16), (-.12, .15), (.20, -.15), (.36, .14))):      # pernas de cadeira antiga, finas e altas demais
    q0 = V(x * .5, y * .35 + .03, .62); P("perna%d" % i, tubo([q0, V(x * 1.3, y * .9, .46)], [.036, .022], 8), fr); P("pe%d" % i, tubo([V(x * 1.3, y * .9, .46), V(x * 1.2, y * 1.05, .10), V(x * 1.3, y * 1.12, .02)], [.022, .026, .014, .030], 8), fr); P("pe%d" % i, elips(V(x * 1.3, y * 1.12, .025), (.034, .040, .026), None, 8, 6), lat); P("joelho%d" % i, elips(V(x * 1.3, y * .9, .46), (.034,) * 3, None, 8, 6), lat)

import json; json.dump({"h": list(map(float, h)), "b": list(map(float, b)), "gav": [list(map(float, S_[j])) for j in range(33, 57, 4)], "tan": [list(map(float, un(np.cross(un(S_[j + 1] - S_[j - 1]), n)))) for j in range(33, 57, 4)]}, open(r"C:\home\claude\v4\novos\ollo_pontos.json", "w"))
k.salvar(.84)
