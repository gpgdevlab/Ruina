"""A joia de gelo da Joia de Inverno (CRYSSE): um cristal torto de faces desiguais, com lascas crescidas em volta, geada no pé e veios por dentro.
uso: python crysse.py <pasta assets/crysse/pixel> [só estas animações, vírgula] [prova.png]      Quem desenha no jogo é scripts/fx_especiais.gd (_joia_gelo)"""
import math, numpy as np, forma as F
from forma import V
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PAL = {"gelo": h("1c4490", "2c66b4", "458fd2", "78bcee", "bce4ff"), "aresta": h("8cc4ee", "b4def8", "d4f0ff", "f0fbff", "ffffff"), "veio": h("6aa4da", "8cc0ea", "b0dcf8", "dcf4ff", "ffffff"), "neve": h("6c9cd0", "98c4ea", "c8e6fa", "ecf8ff", "ffffff"), "racha": h("10204e", "10204e", "18306a", "18306a", "28509a")}
TRACO = (18, 30, 74); ALFA = {"gelo": 132, "aresta": 226, "veio": 176}
rnd = lambda i: (math.sin(i * 127.1 + 11.7) * 43758.5453) % 1.0
def lapida(sem, raio, alt, lados, inclina=0., gira=0.):
    """cristal em pé: faces de larguras diferentes que afinam um pouco para cima e uma ponta fora do centro"""
    pl = [((0, -1, 0), 10.)]
    for i in range(lados):
        a = math.tau * (i + .55 * (rnd(sem + i) - .5)) / lados + gira; af = .035 + .06 * rnd(sem + i * 3); r = raio * (.86 + .26 * rnd(sem + i * 5)); n = V(math.cos(a), af, math.sin(a)); pl.append((n, r / np.linalg.norm(n)))
    for i in range(lados - 1):
        a = math.tau * (i + .6 * rnd(sem + 40 + i)) / (lados - 1) + .5; inc = .75 + .75 * rnd(sem + 50 + i); n = V(math.cos(a), inc, math.sin(a)); pl.append((n, (inc * (alt - raio * .12) + raio * .22 * (rnd(sem + 60 + i) - .5) * 2) / np.linalg.norm(n)))
    return pl
TRINCA = [[(4, 62), (-3, 70), (-9, 84), (-15, 92)], [(4, 62), (9, 74), (6, 88), (12, 101)], [(4, 62), (14, 57), (21, 60)], [(4, 62), (-4, 50), (-2, 36), (-10, 22), (-8, 8)], [(-4, 50), (-16, 45), (-22, 48)], [(-2, 36), (9, 27), (13, 12)]]
def joia(tr):
    grande = lapida(3, 25.5, 116, 7); vizinhos = [((-17, 0, 9), lapida(21, 10.5, 71, 6), 9), ((18, 0, 6), lapida(33, 9.5, 56, 6), -13), ((-5, 0, 17), lapida(47, 7.5, 36, 5), 5)]
    def cena(P):
        Q = F.gira(P, 2, -3.5); d, a = F.poliedro(Q, (0, 0, 0), grande); G, A = [d], [a]
        for c, pl, g in vizinhos: dd, aa = F.poliedro(F.gira(P - V(*c), 2, g), (0, 0, 0), pl); G.append(dd); A.append(aa)
        G = np.stack(G, -1); k = G.argmin(-1); d = G.min(-1); a = np.take_along_axis(np.stack(A, -1), k[..., None], -1)[..., 0]; x, y, z = P[..., 0], P[..., 1], P[..., 2]
        veio = (np.abs(np.sin(x * .16 + y * .055 + z * .11 + 1.5 * F.ruido(x * .8, y * .5, 3))) < .045) & (F.ruido(x * .7, y * .45, 7) > -.12)
        neve = d - 1.1 * np.clip((9 + 5 * F.ruido(x * 1.6, z * 1.5, 1) - y) / 6, 0, 1); L = [(d, "gelo"), (F.pinta(d, a < .85), "aresta"), (F.pinta(d, veio), "veio"), (np.where(neve < d - .4, neve, 60.), "neve")]
        if tr:
            m = np.zeros(d.shape, bool)
            for i, tz in enumerate(TRINCA):
                for (x0, y0), (x1, y1) in list(zip(tz, tz[1:]))[:max(0, tr * 2 - (i > 2) * 2 - (i > 4))]: ab = np.array([x1 - x0, y1 - y0]); t = np.clip(((x - x0) * ab[0] + (y - y0) * ab[1]) / (ab @ ab), 0, 1); m |= np.hypot(x - x0 - t * ab[0], y - y0 - t * ab[1]) < .75
            L.append((np.where(m, d - .06, 60.), "racha"))
        return L
    return cena
def base():
    """lascas que nascem antes, em volta do pé"""
    C = [((-29, 0, 6), 5.5, 33, 27), ((-23, 0, 14), 4.6, 22, 14), ((-37, 0, 8), 3.8, 17, 44), ((29, 0, 4), 6, 38, -23), ((24, 0, 14), 4.6, 24, -9), ((38, 0, 8), 4, 19, -42), ((8, 0, 20), 3.8, 15, -6), ((-10, 0, 21), 3.4, 12, 9)]; pl = [lapida(70 + i * 9, r, a, 5) for i, (_, r, a, _) in enumerate(C)]
    def cena(P):
        R = [F.poliedro(F.gira(P - V(*c), 2, g), (0, 0, 0), q) for (c, _, _, g), q in zip(C, pl)]; G = np.stack([r[0] for r in R], -1); k = G.argmin(-1); d = G.min(-1); a = np.take_along_axis(np.stack([r[1] for r in R], -1), k[..., None], -1)[..., 0]; x, y, z = P[..., 0], P[..., 1], P[..., 2]
        monte = F.ovo(P, (0, -4, 6), (42, 8, 18)) - 1.2 * F.ruido(x * 2, z * 2, 2); return [(d, "gelo"), (F.pinta(d, a < .7), "aresta"), (monte * .8, "neve")]
    return cena
LISTA = {"joia": (4, False), "joia_base": (1, False)}
def quadro(x):
    n, k = x; g = n == "joia"; W, H, ox, oy = (84, 130, 42, 126) if g else (104, 50, 52, 46); im = F.desenha(joia(k) if g else base(), W, H, ox, oy, PAL, TRACO, chao=-1. if g else -3., prof=45, luz=(-.55, .5, .67), corte=(.22, .48, .73, .90))
    if g:      # quase opaco: o corpo de quem ficou preso aparece como sombra
        for m, a in ALFA.items(): [im.__setitem__((( im[..., :3] == c).all(-1) & (im[..., 3] > 0), 3), a) for c in PAL[m]]
    return n, k, im, ox, oy
if __name__ == "__main__": F.principal(quadro, LISTA, PAL)
