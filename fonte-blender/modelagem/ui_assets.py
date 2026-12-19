#!/usr/bin/env python3
"""Assets pixel da interface (uiPixel): fontes-arte dos avisos/relógio, molduras da HUD, céu da tela de título.
uso: python3 ui_assets.py <pasta assets/ui>"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
CINZEL = "/home/ruina/pdm/assets/fontes/cinzel-900.woff2"
PS2P = "/home/ruina/pdm_ui/assets/fontes/press-start-2p-400.woff2"
SS = 6

TINTA = (14, 6, 24)
PALETAS = {
    "ouro": dict(r=[(120, 58, 26), (168, 92, 30), (214, 140, 44), (242, 196, 92), (255, 236, 168), (255, 252, 230)],
                 ext=[(58, 22, 40), (92, 40, 46)], glow=(70, 30, 130)),
    "sangue": dict(r=[(110, 14, 24), (160, 28, 30), (214, 60, 36), (246, 120, 60), (255, 196, 120), (255, 244, 214)],
                   ext=[(46, 8, 20), (78, 16, 26)], glow=(60, 8, 30)),
    "runa": dict(r=[(60, 28, 130), (96, 54, 196), (146, 100, 246), (196, 160, 255), (232, 214, 255), (255, 250, 255)],
                 ext=[(26, 12, 60), (44, 22, 92)], glow=(24, 10, 60)),
}
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?.,-:ÁÂÃÉÊÍÓÔÕÚÇ"


def sh(m, dy, dx):
    o = np.zeros_like(m)
    H, W = m.shape
    ys = slice(max(dy, 0), H + min(dy, 0)); yd = slice(max(-dy, 0), H + min(-dy, 0))
    xs = slice(max(dx, 0), W + min(dx, 0)); xd = slice(max(-dx, 0), W + min(-dx, 0))
    o[ys, xs] = m[yd, xd]
    return o


def dil(m, diag=False):
    o = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if not diag and abs(dy) + abs(dx) > 1: continue
            o |= sh(m, dy, dx)
    return o


def estilizar(m, cap_top, cap, pal, ext_n=2, glow=True):
    H, W = m.shape
    img = np.zeros((H, W, 4), np.uint8)

    def put(mask, cor):
        img[mask, :3] = cor; img[mask, 3] = 255
    ext = np.zeros_like(m)
    for k in range(1, ext_n + 1): ext |= sh(m, k, 0)
    if ext_n >= 2: ext |= sh(m, ext_n, 1)
    ext &= ~m
    corpo = m | ext
    cont = dil(corpo) & ~corpo
    if glow:
        g1 = dil(corpo | cont) & ~(corpo | cont)
        put(g1, pal["glow"])
    put(cont, TINTA)
    put(ext & sh(m, 1, 0), pal["ext"][1])
    put(ext & ~sh(m, 1, 0), pal["ext"][0])
    yy, xx = np.mgrid[0:H, 0:W]
    f = (yy - cap_top) / float(cap)
    banda = np.select([f < 0.10, f < 0.38, f < 0.47, f < 0.53, f < 0.80, f >= 0.80], [3, 4, 5, 2, 2, 1], 2)
    banda = np.where(f < 0, 4, banda)
    R = pal["r"]
    for k in range(len(R)): put(m & (banda == k), R[k])
    alto = m & ~sh(m, 1, 0); esq = m & ~sh(m, 0, 1); baixo = m & ~sh(m, -1, 0); dire = m & ~sh(m, 0, -1)
    put((dire | baixo) & (banda >= 2), R[1]); put((dire | baixo) & (banda < 2), R[0])
    put(esq & ~alto & (banda >= 3), R[4]); put(alto, R[5])
    return img


def glifo_cinzel(f, ch, base_y, H):
    """máscara (H x w) do caractere com a linha de base em base_y"""
    l, t, r, b = f.getbbox(ch)
    w = r - l + 2 * SS
    im = Image.new("L", (w, H * SS), 0)
    asc_ref = f.getbbox("H")[3]  # base das maiúsculas a partir da origem
    ImageDraw.Draw(im).text((SS - l, base_y * SS - asc_ref), ch, font=f, fill=255)
    Wc = (w + SS - 1) // SS
    im = im.crop((0, 0, Wc * SS, H * SS)).resize((Wc, H), Image.BOX)
    g = np.asarray(im) > 118
    # limpeza: pixels soltos
    nb = sum(sh(g, dy, dx).astype(int) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    g = (g & (nb >= 1)) | ((nb >= 3) & ~g)
    return g


def atlas_aviso(cap=20):
    f = ImageFont.truetype(CINZEL, 100 * SS)
    hcap = f.getbbox("H")[3] - f.getbbox("H")[1]
    f = ImageFont.truetype(CINZEL, int(round(100 * SS * cap * SS / hcap)))
    PAD_T = 9           # espaço para acentos
    base = PAD_T + cap  # linha de base (abaixo dela: cauda do Ç/Q)
    H = base + 6
    glifos = [glifo_cinzel(f, ch, base, H) for ch in CHARS]
    CW = max(g.shape[1] for g in glifos) + 8
    CH = H + 6
    COLS = 16
    rows = (len(CHARS) + COLS - 1) // COLS
    for nome, pal in PALETAS.items():
        at = np.zeros((rows * CH, COLS * CW, 4), np.uint8)
        for i, g in enumerate(glifos):
            m = np.zeros((CH, CW), bool)
            xs = np.where(g.any(0))[0]
            if len(xs) == 0: continue
            g2 = g[:, xs.min():xs.max() + 1]
            m[2:2 + H, 3:3 + g2.shape[1]] = g2
            img = estilizar(m, 2 + PAD_T, cap, pal, ext_n=2)
            cx, cy = (i % COLS) * CW, (i // COLS) * CH
            at[cy:cy + CH, cx:cx + CW] = img
        Image.fromarray(at, "RGBA").save(f"{OUT}/fonte_aviso_{nome}.png")
    print("aviso: celula", CW, CH, "base", 2 + base)
    return CW, CH


def atlas_relogio():
    f = ImageFont.truetype(PS2P, 16)
    CW, CH = 22, 24
    at = np.zeros((CH, CW * 10, 4), np.uint8)
    for i, ch in enumerate("0123456789"):
        im = Image.new("L", (CW, CH), 0)
        d = ImageDraw.Draw(im); d.fontmode = "1"
        d.text((3, 3), ch, font=f, fill=255)
        m = np.asarray(im) > 127
        ys = np.where(m.any(1))[0]
        img = estilizar(m, ys.min(), ys.max() - ys.min() + 1, PALETAS["ouro"], ext_n=1, glow=False)
        at[:, i * CW:(i + 1) * CW] = img
    Image.fromarray(at, "RGBA").save(f"{OUT}/fonte_relogio.png")
    # versão vermelha (últimos segundos)
    at = np.zeros((CH, CW * 10, 4), np.uint8)
    for i, ch in enumerate("0123456789"):
        im = Image.new("L", (CW, CH), 0)
        d = ImageDraw.Draw(im); d.fontmode = "1"
        d.text((3, 3), ch, font=f, fill=255)
        m = np.asarray(im) > 127
        ys = np.where(m.any(1))[0]
        at[:, i * CW:(i + 1) * CW] = estilizar(m, ys.min(), ys.max() - ys.min() + 1, PALETAS["sangue"], ext_n=1, glow=False)
    Image.fromarray(at, "RGBA").save(f"{OUT}/fonte_relogio_sangue.png")


if __name__ == "__main__":
    atlas_aviso()
    atlas_relogio()


# ====================================================================== molduras e céu
BRONZE = [(46, 22, 18), (92, 50, 28), (146, 88, 42), (198, 138, 64), (240, 196, 112), (255, 238, 186)]
VIOL = [(34, 14, 70), (80, 36, 160), (146, 94, 240), (210, 174, 255), (250, 240, 255)]


class Tela:
    def __init__(self, w, h):
        self.a = np.zeros((h, w, 4), np.uint8)
        self.w, self.h = w, h

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x, :3] = c[:3]; self.a[y, x, 3] = 255

    def rect(self, x, y, w, h, c):
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, self.w), min(y + h, self.h)
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1, :3] = c[:3]; self.a[y0:y1, x0:x1, 3] = 255

    def hline(self, x0, x1, y, c):
        self.rect(x0, y, x1 - x0 + 1, 1, c)

    def vline(self, x, y0, y1, c):
        self.rect(x, y0, 1, y1 - y0 + 1, c)

    def clear(self, x, y, w, h):
        self.a[y:y + h, x:x + w] = 0

    def save(self, p):
        Image.fromarray(self.a, "RGBA").save(p)


def rebite(t, x, y):
    t.px(x, y, BRONZE[5]); t.px(x + 1, y, BRONZE[3]); t.px(x, y + 1, BRONZE[3]); t.px(x + 1, y + 1, BRONZE[1])


def moldura_barra():
    """P1 (olhando para o centro). 188x20. Janela da vida: x 6..177, y 5..13 (172x9)."""
    W, H = 188, 20
    t = Tela(W, H)
    X1 = 178              # fim da janela; depois vem a ponta de lança
    # corpo do aro (contorno + bronze), cantos chanfrados na esquerda
    t.rect(1, 0, X1 + 1, H, TINTA)
    t.rect(2, 1, X1 - 1, H - 2, BRONZE[2])
    t.hline(2, X1, 1, BRONZE[4]); t.hline(3, X1 - 1, 2, BRONZE[3])
    t.hline(2, X1, H - 2, BRONZE[1]); t.hline(3, X1 - 1, H - 3, BRONZE[1])
    t.vline(2, 1, H - 2, BRONZE[3])
    t.clear(1, 0, 1, 1); t.clear(1, H - 1, 1, 1)
    t.px(2, 1, TINTA); t.px(2, H - 2, TINTA)
    # janela (escura; o jogo pinta a vida por cima)
    t.rect(5, 4, X1 - 4, 11, TINTA)
    t.hline(5, X1 - 1, 15, BRONZE[4])       # brilho abaixo da janela
    # runas gravadas no aro de cima e de baixo (traço violeta com ponto claro)
    for x in range(12, X1 - 4, 14):
        t.px(x, 2, VIOL[1]); t.px(x + 1, 2, VIOL[2]); t.px(x + 2, 2, VIOL[1])
        t.px(x + 1, H - 3, VIOL[0])
    # marcas de 25% na borda inferior da janela
    for k in (1, 2, 3):
        x = 6 + round(172 * k / 4)
        t.px(x, 16, BRONZE[1]); t.px(x, 17, BRONZE[1])
    # ponta de lança (para o relógio)
    for i in range(10):
        meia = 9 - i
        if meia < 0: break
        x = X1 + 1 + i
        t.vline(x, 9 - meia, 10 + meia, TINTA)
        if meia >= 2:
            t.vline(x, 10 - meia + 1, 9 + meia - 1, BRONZE[2])
            t.px(x, 10 - meia + 1, BRONZE[4])
            t.px(x, 9 + meia - 1, BRONZE[1])
    t.px(X1 + 2, 9, VIOL[3]); t.px(X1 + 3, 9, VIOL[2]); t.px(X1 + 2, 10, VIOL[2])
    # janela por cima da ponta (a vida entra um pouco na lança)
    t.rect(5, 4, X1 - 4, 11, TINTA)
    t.rect(6, 5, X1 - 6, 9, (30, 8, 22))
    t.save(f"{OUT}/moldura_barra.png")


def moldura_retrato(n=24, nome="moldura_retrato"):
    """retrato n x n dentro; aro de 3 px; rebites nos cantos e gema embaixo"""
    W = n + 6
    t = Tela(W, W + 3)
    t.rect(0, 0, W, W, TINTA)
    t.rect(1, 1, W - 2, W - 2, BRONZE[2])
    t.hline(1, W - 2, 1, BRONZE[4]); t.vline(1, 1, W - 2, BRONZE[3])
    t.hline(2, W - 2, W - 2, BRONZE[1]); t.vline(W - 2, 2, W - 2, BRONZE[1])
    t.clear(3, 3, n, n)
    t.hline(2, W - 3, 2, TINTA); t.vline(2, 2, W - 3, TINTA)      # sombra interna
    t.hline(3, W - 3, W - 3, BRONZE[3]); t.vline(W - 3, 3, W - 3, BRONZE[3])
    t.clear(3, 3, n, n)
    for (x, y) in ((0, 0), (W - 2, 0), (0, W - 2), (W - 2, W - 2)):
        t.rect(x, y, 2, 2, TINTA)
        rebite(t, x, y)
    # gema violeta pendurada embaixo, no meio
    cx = W // 2
    for dy, larg in ((0, 1), (1, 3), (2, 5), (3, 3), (4, 1)):
        y = W - 3 + dy
        t.hline(cx - larg // 2 - 1, cx + larg // 2 + 1, y, TINTA)
    for dy, larg in ((1, 1), (2, 3), (3, 1)):
        t.hline(cx - larg // 2, cx + larg // 2, W - 3 + dy, VIOL[2])
    t.px(cx - 1, W - 1, VIOL[4]); t.px(cx, W - 2, VIOL[3])
    t.save(f"{OUT}/{nome}.png")


def moldura_relogio():
    """56x40; janela dos números x 9..46, y 9..32 (38x24)"""
    W, H = 56, 40
    t = Tela(W, H)
    # placa octogonal
    def octo(inset, c):
        for y in range(inset, H - inset):
            d = max(0, (inset + 7) - y, y - (H - 1 - inset - 7))
            t.hline(inset + d, W - 1 - inset - d, y, c)
    octo(0, TINTA)
    octo(1, BRONZE[2])
    # chifres / asas no alto
    for s in (0, 1):
        for i in range(6):
            x = 3 + i if s == 0 else W - 4 - i
            t.vline(x, 0 + i // 2, 5 + i // 2, TINTA)
        for i in range(1, 5):
            x = 3 + i if s == 0 else W - 4 - i
            t.vline(x, 1 + i // 2, 4 + i // 2, BRONZE[3])
    # bisel
    for y in range(1, H - 1):
        row = np.where(t.a[y, :, 3] > 0)[0]
        if len(row) < 4: continue
        t.px(row[0] + 1, y, BRONZE[3]); t.px(row[-1] - 1, y, BRONZE[1])
    t.hline(9, W - 10, 1, BRONZE[4]); t.hline(9, W - 10, H - 2, BRONZE[1])
    # janela escura
    t.rect(8, 8, W - 16, H - 16, TINTA)
    t.rect(9, 9, W - 18, H - 18, (22, 10, 34))
    t.hline(9, W - 10, 9, (34, 16, 52))
    # runas nas laterais
    for y in (13, 18, 23, 28):
        t.px(4, y, VIOL[2]); t.px(4, y + 1, VIOL[1])
        t.px(W - 5, y, VIOL[2]); t.px(W - 5, y + 1, VIOL[1])
    # gema no alto e embaixo
    for cy in (3, H - 4):
        cx = W // 2
        t.rect(cx - 2, cy - 1, 4, 3, TINTA); t.rect(cx - 1, cy - 2, 2, 5, TINTA)
        t.rect(cx - 1, cy - 1, 2, 3, VIOL[2]); t.px(cx - 1, cy - 1, VIOL[4])
    rebite(t, 6, 6); rebite(t, W - 8, 6); rebite(t, 6, H - 8); rebite(t, W - 8, H - 8)
    t.save(f"{OUT}/moldura_relogio.png")


def bayer4():
    return np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def ceu_titulo():
    W, H = 480, 270
    B = bayer4()
    stops = [(0, (12, 8, 32)), (60, (30, 16, 66)), (115, (66, 30, 110)), (150, (128, 50, 126)),
             (176, (196, 84, 112)), (196, (240, 140, 84)), (204, (255, 196, 120)), (214, (236, 130, 110)),
             (232, (150, 66, 110)), (252, (72, 30, 86)), (270, (36, 16, 54))]
    a = np.zeros((H, W, 4), np.uint8); a[..., 3] = 255
    cores = [c for _, c in stops]; ys = [y for y, _ in stops]
    for y in range(H):
        # posição entre faixas -> pontilhado ordenado entre as duas cores vizinhas
        k = max(i for i in range(len(ys)) if ys[i] <= y) if y >= ys[0] else 0
        if k >= len(ys) - 1:
            c0 = c1 = cores[-1]; f = 0
        else:
            f = (y - ys[k]) / (ys[k + 1] - ys[k]); c0, c1 = cores[k], cores[k + 1]
        for x in range(W):
            a[y, x, :3] = c1 if f > B[y % 4, x % 4] else c0
    rng = np.random.default_rng(7)
    # estrelas
    for _ in range(140):
        x, y = rng.integers(0, W), rng.integers(0, 120)
        a[y, x, :3] = (200, 190, 255) if rng.random() < 0.6 else (150, 130, 220)
    for _ in range(10):
        x, y = rng.integers(4, W - 4), rng.integers(4, 90)
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            a[y + dy, x + dx, :3] = (255, 250, 255) if (dx, dy) == (0, 0) else (170, 150, 240)
    # luas
    def lua(cx, cy, r, base, sombra, borda):
        for y in range(cy - r - 1, cy + r + 2):
            for x in range(cx - r - 1, cx + r + 2):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if d <= r + 0.3:
                    # sombra no lado direito-baixo (sol poente à esquerda, abaixo)
                    s = ((x - cx) * 0.7 + (y - cy) * 0.5) / r
                    c = base
                    if s > 0.35: c = sombra
                    elif s > 0.15 and B[y % 4, x % 4] < (s - 0.15) * 5: c = sombra
                    if d > r - 1.0: c = borda if s < 0.2 else sombra
                    a[y, x, :3] = c
    lua(432, 106, 24, (236, 214, 240), (168, 132, 196), (255, 246, 250))
    for (x, y, r) in ((424, 100, 4), (438, 116, 3), (444, 96, 2), (418, 114, 2)):
        for yy in range(y - r, y + r + 1):
            for xx in range(x - r, x + r + 1):
                if (xx - x) ** 2 + (yy - y) ** 2 <= r * r and a[yy, xx, 0] > 200: a[yy, xx, :3] = (206, 180, 222)
    lua(54, 104, 8, (196, 236, 236), (110, 150, 176), (240, 255, 255))
    Image.fromarray(a, "RGBA").save(f"{OUT}/titulo_ceu.png")


def nuvens():
    """faixa de nuvens 480x70 que se repete na horizontal (rola devagar)"""
    W, H = 480, 70
    t = Tela(W, H)
    rng = np.random.default_rng(3)
    cores = [(92, 40, 104), (150, 62, 120), (214, 104, 112), (252, 168, 120)]
    for camada, (y0, n, rmax) in enumerate(((22, 14, 14), (38, 18, 12), (52, 22, 10))):
        for _ in range(n):
            cx = rng.integers(0, W); cy = y0 + rng.integers(-4, 5); rx = rng.integers(rmax, rmax * 3); ry = rng.integers(4, rmax // 2 + 5)
            for y in range(cy - ry, cy + ry + 1):
                if not 0 <= y < H: continue
                for xx in range(cx - rx, cx + rx + 1):
                    if ((xx - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                        x = xx % W
                        # luz vem de baixo (horizonte): base clara, topo escuro
                        f = (y - (cy - ry)) / (2 * ry + 1)
                        k = 1 + camada * 0 + (1 if f > 0.6 else 0) + (1 if f > 0.85 else 0) - (1 if f < 0.25 else 0)
                        k = max(0, min(3, k + (camada == 2)))
                        t.px(x, y, cores[k])
    t.save(f"{OUT}/titulo_nuvens.png")


def ilhas():
    """silhuetas: ilha flutuante com o santuário partido (480x150, embaixo da tela)"""
    W, H = 480, 150
    t = Tela(W, H)
    esc = (26, 12, 40); med = (44, 20, 62); borda = (250, 150, 96); borda2 = (190, 80, 100)
    rng = np.random.default_rng(11)
    # ilhas pequenas ao fundo
    for (cx, cy, rx) in ((70, 40, 26), (150, 26, 12), (420, 50, 20)):
        for y in range(cy, cy + rx):
            k = (y - cy) / rx
            meia = int(rx * (1 - k) ** 0.7)
            t.hline(cx - meia, cx + meia, y, med)
        t.hline(cx - rx, cx + rx, cy, borda2)
        t.rect(cx - rx, cy - 2, 2 * rx + 1, 2, med)
        t.hline(cx - rx + 1, cx + rx - 1, cy - 2, borda2)
    # ilha principal: borda de cima reta (chão do santuário), fundo rochoso irregular com estratos
    cx, top = 240, 92
    larg = 186
    prof = np.zeros(2 * larg + 1)
    rw = 0.0
    for i in range(2 * larg + 1):
        u = (i - larg) / larg
        rw = rw * 0.85 + rng.normal(0, 2.2)
        prof[i] = max(3, (1 - abs(u) ** 1.6) * 64 + rw + (6 * np.sin(i * 0.21) if abs(u) < 0.8 else 0))
    for i in range(2 * larg + 1):
        x = cx - larg + i
        d = int(prof[i])
        t.vline(x, top, min(H - 1, top + d), esc)
        # estratos mais claros
        for k in (8, 19, 33):
            if d > k + 2 and (i // 5 + k) % 3 != 0: t.px(x, top + k + (i // 23) % 2, med)
    # pedras soltas penduradas
    for _ in range(9):
        x = cx + int(rng.integers(-150, 150)); y = top + int(prof[x - cx + larg]) + int(rng.integers(3, 9)); r = int(rng.integers(1, 4))
        t.rect(x - r, y - r, 2 * r + 1, 2 * r, esc); t.hline(x - r, x + r, y - r, med)
    t.hline(cx - larg, cx + larg, top, borda)
    t.hline(cx - larg + 1, cx + larg - 1, top + 1, borda2)
    # ruínas: colunas partidas e um arco
    def coluna(x, h, larg=8):
        y0 = top - h
        t.rect(x, y0, larg, h, esc)
        t.vline(x, y0, top - 1, borda2)
        t.rect(x - 2, top - 4, larg + 4, 4, esc); t.hline(x - 2, x + larg + 1, top - 4, borda2)
        # topo quebrado
        for i in range(larg):
            q = int(rng.integers(0, 4))
            t.clear(x + i, y0, 1, q)
            t.px(x + i, y0 + q, borda2)
        t.rect(x - 1, y0 + 6, larg + 2, 3, esc) if h > 30 else None
    for (x, h) in ((96, 34), (124, 52), (330, 46), (356, 28), (384, 40)):
        coluna(x, h)
    # arco central (portal partido): dois pilares e meio arco, runa acesa no pilar
    ax, aw, ah = 210, 60, 50
    t.rect(ax, top - ah, 11, ah, esc); t.rect(ax + aw - 11, top - ah + 18, 11, ah - 18, esc)
    rc = aw / 2; cxa = ax + rc; cya = top - ah
    for y in range(int(cya - rc - 1), int(cya) + 1):
        for x in range(ax, ax + aw):
            d = ((x + 0.5 - cxa) ** 2 + (y + 0.5 - cya) ** 2) ** 0.5
            if rc - 11 <= d <= rc and x < cxa + 10 - (cya - y) * 0.2:
                t.px(x, y, esc)
                if d > rc - 1: t.px(x, y, borda2)
    t.vline(ax, top - ah, top - 1, borda2)
    for (x, y) in ((ax + 4, top - 34), (ax + 5, top - 35), (ax + 6, top - 34), (ax + 5, top - 33), (ax + 5, top - 31),
                   (ax + 5, top - 37), (ax + aw - 6, top - 22), (ax + aw - 7, top - 21), (ax + aw - 5, top - 21)):
        t.px(x, y, VIOL[3])
    t.px(ax + 5, top - 34, VIOL[4])
    # raízes / pedras penduradas embaixo
    t.save(f"{OUT}/titulo_ilhas.png")


if __name__ == "__main__":
    moldura_barra(); moldura_retrato(); moldura_retrato(32, "moldura_mini"); moldura_retrato(96, "moldura_grande")
    moldura_relogio(); ceu_titulo(); nuvens(); ilhas()
    print("molduras/ceu ok")
