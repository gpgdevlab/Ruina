#!/usr/bin/env python3
"""Logotipo pixel 'RUÍNA ARCANA' (uiPixel). uso: python3 ui_logo.py <saida.png>"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
FONTE = "/home/ruina/pdm/assets/fontes/cinzel-decorative-900.woff2"
CAP = 30          # altura das maiúsculas na tela base
SS = 6

# paleta (ouro velho -> ouro claro, bronze, violeta)
TINTA = (14, 6, 24)
EXTR = [(58, 22, 40), (92, 40, 46)]
OURO = [(120, 58, 26), (168, 92, 30), (214, 140, 44), (242, 196, 92), (255, 236, 168), (255, 252, 230)]
VIOL = [(40, 16, 86), (86, 40, 170), (150, 96, 240), (214, 176, 255), (250, 240, 255)]


def mascara_texto(txt, cap, track=2, espaco=9):
    f = ImageFont.truetype(FONTE, 100 * SS)
    bb = f.getbbox("H")
    hcap = bb[3] - bb[1]
    size = int(round(100 * SS * cap * SS / hcap))
    f = ImageFont.truetype(FONTE, size)
    asc = f.getbbox("Í")[1]
    base_b = f.getbbox("H")[3]
    cols = []
    for ch in txt:
        if ch == " ":
            cols.append(np.zeros((1, espaco), bool)); continue
        l, t, r, b = f.getbbox(ch)
        w = r - l + 2 * SS
        hh = base_b - asc + 4 * SS
        im = Image.new("L", (w, hh), 0)
        ImageDraw.Draw(im).text((SS - l, 2 * SS - asc), ch, font=f, fill=255)
        W, H = (w + SS - 1) // SS, (hh + SS - 1) // SS
        im = im.crop((0, 0, W * SS, H * SS)).resize((W, H), Image.BOX)
        g = np.asarray(im) > 118
        xs = np.where(g.any(0))[0]
        g = g[:, xs.min():xs.max() + 1]
        cols.append(g)
    H = max(c.shape[0] for c in cols)
    out = []
    for c in cols:
        c2 = np.zeros((H, c.shape[1]), bool); c2[:c.shape[0]] = c
        out.append(c2); out.append(np.zeros((H, track), bool))
    return np.concatenate(out[:-1], 1)


def sh(m, dy, dx):
    o = np.zeros_like(m)
    H, W = m.shape
    ys = slice(max(dy, 0), H + min(dy, 0)); yd = slice(max(-dy, 0), H + min(-dy, 0))
    xs = slice(max(dx, 0), W + min(dx, 0)); xd = slice(max(-dx, 0), W + min(-dx, 0))
    o[ys, xs] = m[yd, xd]
    return o


def dil(m, r=1, diag=True):
    o = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if not diag and abs(dy) + abs(dx) > r: continue
            o |= sh(m, dy, dx)
    return o


def limpar(m):
    # tira pixels soltos e preenche furos de 1 px
    nb = sum(sh(m, dy, dx).astype(int) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    m = m & (nb >= 1)
    m = m | ((nb >= 3) & ~m)
    return m


def runa(c, k):
    """runas inventadas 5x7 (traços), desenhadas em c (ImageDraw) na posição k"""
    pass


RUNAS = [   # runas inventadas (hastes e ganchos angulosos)
    ["..#..", ".###.", "#.#.#", "..#..", "..#..", ".#.#.", "#...#"],
    ["#...#", ".#.#.", "..#..", ".#.#.", "#...#", "..#..", "..#.."],
    ["..#..", "..##.", "..#.#", "..##.", "..#..", ".##..", "#.#.."],
    ["..#..", ".#.#.", "#...#", ".#.#.", "..#..", "..#..", ".###."],
    ["#.#.#", "#.#.#", ".###.", "..#..", ".###.", "#.#.#", "#.#.#"],
    ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    ["..#..", "#.#.#", ".###.", "..#..", "..#..", "..#..", "..#.."],
    ["#..#.", ".#.#.", "..##.", "...#.", "..##.", ".#.#.", "#..#."],
]


def main():
    m = mascara_texto("RUÍNA ARCANA", CAP)
    m = limpar(m)
    pad = 8
    m = np.pad(m, ((pad, pad + 16), (pad, pad)))
    H, W = m.shape
    ys, xs = np.where(m)
    top = ys.min(); bot = ys.max()
    # faixa de altura de cada pixel dentro da linha das maiúsculas (acento fica acima)
    cap_top = bot - CAP + 1
    img = np.zeros((H, W, 4), np.uint8)

    def put(mask, cor):
        img[mask, :3] = cor; img[mask, 3] = 255

    # 1) extrusão (profundidade) para baixo-direita
    ext = (sh(m, 1, 0) | sh(m, 2, 0) | sh(m, 3, 1) | sh(m, 2, 1)) & ~m
    # 2) contorno de tinta ao redor de letra+extrusão
    corpo = m | ext
    cont = dil(corpo, 1, diag=False) & ~corpo
    # 3) brilho violeta: anel sólido + anel pontilhado
    g1 = dil(corpo | cont, 1, diag=False) & ~(corpo | cont)
    g2 = dil(corpo | cont | g1, 1, diag=True) & ~(corpo | cont | g1)
    yy, xx = np.mgrid[0:H, 0:W]
    put(g2 & ((yy + xx) % 2 == 0), VIOL[0])
    put(g1, VIOL[1])
    put(cont, TINTA)
    put(ext & sh(m, 1, 0), EXTR[1])
    put(ext & ~sh(m, 1, 0), EXTR[0])
    # 4) ouro em faixas por altura (metal de fliperama): claro no alto, linha de reflexo, bronze embaixo
    f = (yy - cap_top) / float(CAP)
    banda = np.select([f < 0.10, f < 0.38, f < 0.46, f < 0.52, f < 0.78, f >= 0.78],
                      [3, 4, 5, 2, 2, 1], 2)
    banda = np.where(f < 0, 4, banda)  # acento
    for k in range(len(OURO)):
        put(m & (banda == k), OURO[k])
    # 5) bisel: borda de cima/esquerda clara, de baixo/direita escura
    alto = m & ~sh(m, 1, 0)
    esq = m & ~sh(m, 0, 1)
    baixo = m & ~sh(m, -1, 0)
    dire = m & ~sh(m, 0, -1)
    put((dire | baixo) & (banda >= 2), OURO[1])
    put((dire | baixo) & (banda < 2), OURO[0])
    put(esq & ~alto & (banda >= 3), OURO[4])
    put(alto, OURO[5])
    # 6) linha de runas embaixo, entre dois filetes com losangos
    y0 = bot + 7
    x0, x1 = xs.min() + 4, xs.max() - 4
    n = 8; rw = 5; gap = 9
    larg = n * rw + (n - 1) * gap
    rx = (x0 + x1) // 2 - larg // 2
    for xline in [(x0, rx - 6), (rx + larg + 6, x1)]:
        a, b = xline
        img[y0 + 3, a:b + 1, :3] = OURO[2]; img[y0 + 3, a:b + 1, 3] = 255
        img[y0 + 2, a:b + 1, :3] = TINTA; img[y0 + 2, a:b + 1, 3] = 255
        img[y0 + 4, a:b + 1, :3] = TINTA; img[y0 + 4, a:b + 1, 3] = 255
        for cx in (a, b):
            for dy, dx in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-2, 0), (2, 0)):
                img[y0 + 3 + dy, cx + dx, :3] = VIOL[3] if (dy, dx) == (0, 0) else VIOL[1]; img[y0 + 3 + dy, cx + dx, 3] = 255
    for k in range(n):
        r = RUNAS[k % len(RUNAS)]
        bx = rx + k * (rw + gap)
        rm = np.zeros((H, W), bool)
        for j, row in enumerate(r):
            for i, ch in enumerate(row):
                if ch == "#": rm[y0 + j, bx + i] = True
        put(dil(rm, 1, diag=False) & ~rm & (img[..., 3] == 0), VIOL[0])
        put(rm, VIOL[3])
        put(rm & ~sh(rm, 1, 0), VIOL[4])
    # recorta
    ys, xs = np.where(img[..., 3] > 0)
    img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(img, "RGBA").save(OUT)
    print("logo", img.shape)


main()
