"""As máscaras da Mãe das Mil Faces: usadas por mae.py (o corpo) e mae_broto.py (a raiz que brota do chão)."""
from irmas import *
COR = {"osso": 0, "osso_v": 1, "osso_r": 2}      # posição do material na lista MATS de quem usa
def mascara(p, n, t_, tipo, k, up=Z_):
    """partes de uma máscara: p centro, n para onde olha, t_ tamanho, tipo 0 lisa, 1 comprida, 2 de chifres, 3 de um olho, 4 de coroa; k cor"""
    n = un(n); up = un(np.asarray(up) - n * (np.asarray(up) @ n)); s = np.cross(up, n); q = lambda a, b, c_: np.asarray(p) + t_ * (s * a + up * b + n * c_); G = []; nn = 16; k = COR[k]; lg = {0: (.40, .52), 1: (.30, .66), 2: (.48, .40), 3: (.36, .50), 4: (.42, .46)}[tipo]; R = []
    for r, z in ((1.0, -.16), (1.06, -.08), (1., .02), (.72, .17), (.30, .25)): G += [q(r * lg[0] * math.cos(f) * (1 - .25 * (math.sin(f) < 0) * abs(math.sin(f))), r * lg[1] * math.sin(f), z) for f in np.arange(nn) * 2 * math.pi / nn]
    G.append(q(0, 0, .27)); R.append((np.array(G), [(i * nn + j, i * nn + (j + 1) % nn, (i + 1) * nn + (j + 1) % nn, (i + 1) * nn + j) for i in range(4) for j in range(nn)] + [(4 * nn + j, 4 * nn + (j + 1) % nn, 5 * nn) for j in range(nn)], k)); R.append((np.array(G[:nn]), [tuple(range(nn))[::-1]], 3))
    ol = {0: ((-.17, .10, .115, .085), (.17, .10, .115, .085)), 1: ((-.12, .12, .075, .13), (.12, .12, .075, .13), (0, .38, .06, .07)), 2: ((-.24, .03, .10, .10), (.24, .03, .10, .10), (-.10, .18, .06, .06), (.10, .18, .06, .06)), 3: ((0, .10, .20, .13),), 4: ((-.18, .04, .12, .055), (.18, .04, .12, .055))}[tipo]
    fun = lambda a, b: .27 - .62 * ((a / lg[0]) ** 2 + (b / lg[1]) ** 2) * .42      # quanto a casca sai naquele ponto
    for a, b, w, h_ in ol: R.append((*bola(q(a, b, fun(a, b)), (t_ * w, t_ * .055, t_ * h_), 10, 6, (s, n, up)), 3))
    if tipo == 3: R.append((*bola(q(0, .10, fun(0, .1) + .05), (t_ * .085, t_ * .04, t_ * .085), 8, 5, (s, n, up)), 4))
    bo = {0: (-.26, .13, .035), 4: (-.24, .10, .11), 2: (-.20, .22, .03), 1: (-.42, .07, .05), 3: (-.24, .05, .05)}[tipo]; R.append((*bola(q(0, bo[0], fun(0, bo[0])), (t_ * bo[1], t_ * .05, t_ * bo[2]), 8, 5, (s, n, up)), 3))
    R.append((*tubo([q(0, .45 * lg[1] / .5, .10), q(0, .26, fun(0, .26) + .03), q(0, .02 if tipo != 3 else .26, fun(0, .02) + .05)], [.030 * t_, .040 * t_, .034 * t_], 5), k))
    chi = lambda p0, d, L, g, m: (*tubo([p0, p0 + un(d) * L * .55, p0 + un(d + up * .35) * L], [g, g * .7, g * .12], 6), m)
    if tipo == 1: R.append(chi(q(0, -.1, .2), n * 1. - up * .9, t_ * .26, t_ * .07, k))
    if tipo == 2: R += [chi(q(x * .36, .28, .0), up * 1. + s * x * .7, t_ * .42, t_ * .08, 5) for x in (1, -1)]
    if tipo == 4: R += [chi(q(x * .16, .40, .0), up * 1. + s * x * .25, t_ * .30, t_ * .07, 5) for x in (1, 0, -1)]
    return R
LUTA = [(0, "osso"), (1, "osso_r"), (3, "osso_v")]      # lisa: karatê; comprida: capoeira; de um olho: muay thai
def garra(p, n, t_, tipo, de, g=.018, ang=(-38, 28, 96, 152, 218)):
    """dedos de raiz que saem de `de`, passam por trás da máscara e fecham por cima da borda dela: é o que faz ler como mão segurando"""
    n = un(n); up = un(Z_ - n * (Z_ @ n)); s = np.cross(up, n); lg = {0: (.40, .52), 1: (.30, .66), 2: (.48, .40), 3: (.36, .50), 4: (.42, .46)}[tipo]; R = []; p = np.asarray(p)
    for k, a in enumerate(ang):
        c, z = math.cos(math.radians(a)), math.sin(math.radians(a)); e = s * c * lg[0] * (1 - .25 * (z < 0) * abs(z)) + up * z * lg[1]; e = e * t_
        R.append((*tubo([de, p + e * .45 - n * t_ * .30, p + e * 1.10 - n * t_ * .14, p + e * 1.10 + n * t_ * .08, p + e * .80 + n * t_ * .23], [g, g * 1.05, g * .95, g * .8, g * .2], 6), 0))
    return R
