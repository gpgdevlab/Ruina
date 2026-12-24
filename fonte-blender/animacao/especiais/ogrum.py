"""Três Golpes de Forja (OGRUM): a bigorna de basalto, do frio à brasa, e a baforada da têmpera. A bigorna sai uma vez por roupa que troca a pedra ou a lava.
uso: python ogrum.py <pasta assets/ogrum/pixel> [só estas, vírgula] [prova.png]      Quem desenha no jogo é scripts/esp_ogrum.gd"""
import math, numpy as np, forma as F
from forma import V, capsula, bola, caixa
h = lambda *a: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in a]
PEDRA, MAGMA = h("140e10", "2c2224", "4a3e3e", "74645e", "a8988c"), h("a02810", "d8501a", "f88a28", "ffc04a", "fff0a0")
ROUPA = {"": (PEDRA, MAGMA), "_marmore": (h("353d62", "6b7399", "9ea4c4", "d2d4e8", "ffffff"), h("896620", "b88c34", "e4b84a", "f7d45e", "ffffb1")), "_forja_apagada": (PEDRA, h("1a3892", "2c58c0", "5a96f0", "9cc8ff", "e6f4ff"))}
VAPOR = h("7c8098", "a4a8bc", "ccd0de", "eceef6", "ffffff"); TRACO = (14, 8, 10); X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
def mistura(a, b, k): return [tuple(int(p + (q - p) * k) for p, q in zip(u, v)) for u, v in zip(a, b)]
def bigorna(calor):
    def cena(P0):
        P = F.gira(F.gira(P0, 0, 13), 1, -20); x, y, z = P[..., 0], P[..., 1], P[..., 2]; rug = .35 * F.ruido(x * 1.3 + z, y * 1.3 - z * .7, 2)
        pe = caixa(P, (0, 3, 0), X, Y, Z, (19, 3.6, 10), 1.6); arco = np.hypot(np.hypot(x, (y + 2.5)) - 7, 0) ; pe = np.maximum(pe, -(np.hypot(x / 1.5, y + 3) - 6)); cin = np.interp(y, [4, 9, 16, 24, 31, 36], [14, 9.5, 6.6, 6.4, 10, 15]); corpo = np.maximum(np.maximum(np.abs(x) - cin, np.abs(z) - np.interp(y, [4, 10, 18, 28, 36], [8, 6, 5, 6, 8])) * .72, np.maximum(4 - y, y - 37))
        mesa = caixa(P, (-1.5, 42, 0), X, Y, Z, (20, 6.4, 8.5), 1.0); degrau = caixa(P, (19.5, 43, 0), X, Y, Z, (3.5, 3.4, 7), .8); chif = F.funde(capsula(P, (22, 42.6, 0), (30, 43.6, 0), 4.6, 3.6), capsula(P, (30, 43.6, 0), (39, 46.4, 0), 3.6, .7), 1.5); talao = np.maximum(caixa(P, (-22, 45, 0), X, Y, Z, (6, 3.4, 8.2), .8), -(y - 38 - (x + 28) * -.0))
        d = np.min([F.funde(pe, corpo, 2.5), F.funde(mesa, corpo, 1.5), degrau, chif, talao], 0) - rug; furo = np.maximum(np.maximum(np.abs(x + 21) - 1.8, np.abs(z - 1) - 1.8), 40 - y); d = np.maximum(d, -furo)
        topo = (y > 47.0) & (x < 23.4)                                                                                                                    # a face, que esquenta a cada martelada
        r1 = np.abs(x + 2.5 * np.sin(y * .42) + 1.2 * np.sin(y * 1.1)) < .62; racha = (r1 & (y > 7) & (y < 33)) | ((np.abs(y - 4.5 - 1.3 * np.sin(x * .55)) < .55) & (np.abs(x) > 9)) | ((np.abs(x - 13 - (y - 36) * .5) < .5) & (y > 36) & (y < 44)); racha &= z > 0
        m = np.maximum(np.abs(np.abs(x + 3) * 1.15 - (45 - y)) - .75, np.maximum(37.6 - y, y - 45)) < 0; m &= (z > 4)                                              # marca do ferreiro
        fio = (np.abs(y - 36.4) < .55) & (z > 0) & (np.abs(x) < 21)
        return [(d * .8, "pedra"), (F.pinta(d * .8 - .03, topo), "face"), (F.pinta(d * .8 - .04, racha | m | fio), "lava")]
    return cena
S = np.random.RandomState(11); NUV = [(i * .04, S.uniform(.1, 1.3), S.uniform(.7, 1.4), (.35, 1.15, .7, 1.3, .5, .95, 1.25, .8, .6)[i], (.62, 1.0, .8, .72, .7, .95, .62, .6, .75)[i], S.rand(8) * 6.28, S.uniform(-5, 5)) for i in range(9)]
def vapor(t):
    """a baforada inteira no instante t: cada nuvem é um punhado de bolas fundidas que incha, sobe e rola"""
    def cena(P):
        L = []
        for t0, vx, vy, vel, tam, fz, cz in NUV:
            u = t - t0
            if u <= 0: continue
            n = math.hypot(vx, vy); dist = 74 * (1 - math.exp(-3.4 * u)) * vel + u * 12; cx, cy = vx / n * dist - 4, vy / n * dist + u * 9; R = (5 + 15 * (1 - math.exp(-5 * u))) * tam * max(.0, 1 - max(0, u - .62) * .9)
            if R < 1.5: continue
            for j in range(7): an = fz[j] + u * 1.6 * (1 if j % 2 else -1); q = .62 if j else 0; L.append(bola(P, (cx + math.cos(an) * R * q, cy + math.sin(an) * R * q * .8, cz + math.sin(fz[j] * 3) * R * .45), R * (.62 if j else .74)))
        if not L: L = [bola(P, (0, 2, 0), 3)]
        d = np.min(L, 0); x, y, z = P[..., 0], P[..., 1], P[..., 2]; return [(d - .5 * F.ruido(x * .9 + z * .5, y * .9 - t * 22, 5) - .25 * F.ruido(x * 2.2, y * 2.2 - t * 30, 9), "vapor")]
    return cena
TV = 14; LISTA = {**{"bigorna" + r: (5, False) for r in ROUPA}, "vapor": (TV, False)}
def quadro(x):
    n, k = x
    if n != "vapor":
        pe, ma = ROUPA[n[7:]]; face = [mistura(pe, ma, .0), mistura(pe, ma, .45), mistura(pe, ma, .85), ma, mistura(ma, [(255, 255, 240)] * 5, .45)][k]
        return n, k, F.desenha(bigorna(k), 84, 66, 36, 60, {"pedra": pe, "face": face, "lava": ma}, TRACO, prof=44, passos=52, chao=0, corte=(.14, .32, .56, .82)), 36, 60
    t = k / TV * 1.15 + .03; W, H, ox, oy = 164, 156, 48, 146; im = F.desenha(vapor(t), W, H, ox, oy, {"vapor": VAPOR}, (70, 72, 92), prof=40, passos=40, luz=(-.35, .75, .56), corte=(.10, .26, .46, .72))
    q = max(0, (t - .62) / .56)
    if q > 0: r = np.random.RandomState(3); g = r.rand(H // 6 + 1, W // 6 + 1).repeat(6, 0).repeat(6, 1)[:H, :W] * .30 + r.rand(H // 3 + 1, W // 3 + 1).repeat(3, 0).repeat(3, 1)[:H, :W] * .35 + r.rand(H, W) * .35; im[g < .16 + q * .62] = 0
    return n, k, im, ox, oy
if __name__ == "__main__": F.principal(quadro, LISTA, VAPOR)
