"""A explosão do Fogo de Cobertura (Colosso de Ferro): 14 quadros de fogo que esfria e vira fumaça, na paleta dele.
Campo de bolas somadas e rasgado por ruído; o calor cai com o tempo, com a altura e na beirada. uso: python colosso_obus.py <saida.png>"""
import sys
import numpy as np
from PIL import Image
W, H, N = 96, 112, 14; r = np.random.default_rng(11)
PAL = np.array([(255, 246, 214), (255, 212, 116), (246, 146, 52), (196, 78, 38), (112, 44, 40), (86, 76, 90), (58, 52, 68), (34, 30, 44)], np.uint8)      # do mais quente à fumaça escura
def ruido(p, dx, dy):
    """ruído suave de período p, deslocado (o fogo sobe)"""
    g = R[p]; y, x = np.mgrid[0:H, 0:W].astype(float); x = (x + dx) / p; y = (y + dy) / p; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); q = lambda a, b: g[b % 64, a % 64]
    return (q(i, j) * (1 - u) + q(i + 1, j) * u) * (1 - v) + (q(i, j + 1) * (1 - u) + q(i + 1, j + 1) * u) * v
R = {p: r.random((64, 64)) for p in (22, 11, 5)}
B = [((i % 5) / 2 - 1 + r.uniform(-.2, .2), r.uniform(0, 1), r.uniform(.7, 1.25), r.uniform(0, .10)) for i in range(20)]
o = np.zeros((H, W * N, 4), np.uint8); yy, xx = np.mgrid[0:H, 0:W].astype(float); cx, base = W / 2, H - 6
for f in range(N):
    k = f / (N - 1); s = k ** .42; campo = np.zeros((H, W))
    for a, b, t, n in B:
        kk = np.clip((k - n) / (1 - n), 0, 1); q = kk ** .42; x = cx + a * (7 + 25 * q) * (.55 + .45 * b); y = base - 6 - b * (18 + 66 * q) - 7 * kk; raio = (6 + 11 * min(1, kk * 9)) * t * (1 if kk < .45 else 1 - (kk - .45) * .75)
        if kk > 0: campo += np.exp(-(((xx - x) / raio) ** 2 + ((yy - y) / (raio * .92)) ** 2) * 1.25)
    if f == 0: campo += 1.3 * np.exp(-(((xx - cx) / 20) ** 2 + ((yy - base + 7) / 9) ** 2))
    n = .5 * ruido(22, 0, 70 * s) + .32 * ruido(11, 13, 95 * s) + .18 * ruido(5, 5, 120 * s); d = campo * (.12 + 1.75 * n); corte = .36 + max(0, k - .45) * .95; m = (d > corte) & (yy < base + 1)
    calor = np.clip((d - corte) * .85, 0, 1) * .55 + (1 - k) ** 1.7 * 1.05 - .30 * np.clip((base - yy) / 90, 0, 1) - .20 + (n - .5) * .9; i = np.digitize(-calor, [-.86, -.66, -.46, -.29, -.15]) ; i = np.where((i == 5), np.where(n + (cx - xx) * .004 - (yy - base + 45) * .004 > .50, 5, 6), i)
    dentro = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1); i = np.where(m & ~dentro, np.where(i < 3, i + 1, 7), i)
    q = np.zeros((H, W, 4), np.uint8); q[m, :3] = PAL[i[m]]; q[m, 3] = 255; o[:, f * W:(f + 1) * W] = q
Image.fromarray(o).save(sys.argv[1])
