#!/usr/bin/env python3
"""FX do especial da ISKRA ("Coro dos Ancestrais") em pixel art, na linguagem de fx_build.py (cópia de crysse_fx.py).

Saída: /home/ruina/pdm/assets/iskra/pixel/fx_iskra.json + fx_iskra_0.png ; prévia out/iskra/folha_fx.png
  coro_lancamento  poeira dourada subindo do pé do cajado (origem: chão onde o cajado bate)
  coro_onda        (loop) leque de 3 silhuetas de pó dourado translúcido (dither), ~84 px, véus esvoaçando
  coro_fim         silhuetas se desfazendo em pó
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/ruina/work/scripts")
from fx_build import Cv, pal, star_pts, to_rgba

OUT = "/home/ruina/pdm/assets/iskra/pixel"
PREV = "/home/ruina/work/out/iskra"
FPS = 15
P_GOLD = pal('#3a2008', '#8a5a16', '#c8902a', '#f0c860', '#fff0b8', '#ffffff', '#ff9a28')
#             1 contorno 2 ouro-esc  3 ouro     4 ouro-cl  5 creme    6 branco   7 âmbar


def figure(cv, x0, h, lean, ph, dark=False, holes=0.5, dis=0.0, rng=None):
    """silhueta de pó: figura de véu (cabeça coberta, manto que alarga até a barra, braço erguido à frente,
    tiras do véu esvoaçando para trás). Interior pontilhado = translúcido; borda e brilhos cheios."""
    L = cv.new()
    def P(x, y): return (x0 + x + lean * (-y), y)
    hw = h * 0.21; sw = h * 0.10; hy = -h * 0.80
    hem = []
    n = 9
    for k in range(n + 1):
        t = k / n; xx = -hw + 2 * hw * t
        hem.append(P(xx, -1.5 - 1.5 * math.sin(ph + t * 7.0)))
    body = hem[::-1] + [P(sw * 1.1, hy + h * 0.10), P(sw * 0.7, hy), P(-sw * 0.9, hy), P(-sw * 1.3, hy + h * 0.12)]
    L.poly([P(-hw, -1)] + body[:] , 3)
    L.poly(body, 3)
    hx, hyy = P(0, hy - h * 0.07)
    L.disc(hx, hyy, h * 0.085, 3)
    L.poly([P(-h * 0.08, hy - h * 0.12), P(h * 0.05, hy - h * 0.16), P(h * 0.09, hy - h * 0.06), P(-h * 0.1, hy + h * 0.02)], 3)
    # braço erguido à frente (palma aberta)
    a0 = P(sw * 0.6, hy + h * 0.06); a1 = P(sw * 0.6 + h * 0.22, hy - h * 0.06 + 2 * math.sin(ph))
    L.line(a0, a1, 3, w=max(2, int(h * 0.05)))
    L.disc(a1[0], a1[1], max(1.5, h * 0.03), 3)
    # tiras do véu esvoaçando para trás
    for j in range(3):
        y0 = hy + h * (0.02 + 0.07 * j)
        pts = []
        for k in range(7):
            t = k / 6
            pts.append(P(-sw - h * 0.30 * t, y0 + h * 0.10 * t + 3 * math.sin(ph * 1.3 + t * 5 + j)))
        for p_, q_ in zip(pts, pts[1:]):
            L.line(p_, q_, 3, w=max(1, int(3 - j * 0.7)))
    solid = L.a > 0
    L.outline(1, conn=4)
    edge = (L.a == 1)
    # sombreado: luz pela frente-cima (direita), sombra embaixo/atrás
    ys, xs = np.nonzero(solid)
    if len(xs):
        cxm = xs.mean()
        sh = solid & (np.arange(cv.w)[None, :] < cxm - h * 0.06) & (np.arange(cv.h)[:, None] > cv.oy - h * 0.45)
        L.a[sh] = 2
        lt = solid & (np.arange(cv.w)[None, :] > cxm + h * 0.03) & (np.arange(cv.h)[:, None] < cv.oy - h * 0.40)
        L.a[lt] = 4
    if dark: L.a[L.a == 4] = 3; L.a[L.a == 3] = 2
    # interior translúcido: pontilhado (longe da borda)
    pad = np.pad(solid, 2)
    core = solid.copy()
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            core &= pad[2 + dy:2 + dy + cv.h, 2 + dx:2 + dx + cv.w]
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    chk = ((xx + yy) % 2 == 0) if holes >= 0.5 else ((xx % 2 == 0) & (yy % 2 == 0))
    L.a[core & chk] = 0
    # olhos âmbar na fenda do véu
    ex, ey = P(h * 0.04, hy - h * 0.075)
    L.px(ex, ey, 7); L.px(ex + 1, ey, 7); L.px(ex - 2, ey, 7)
    if dis > 0:
        r = rng or random.Random(1)
        on = np.argwhere(L.a > 0)
        for (y, x) in on:
            up = (cv.oy - y) / max(1.0, h)
            if r.random() < dis * (0.6 + 0.8 * up):
                L.a[y, x] = 0
    return L


def dust(cv, x, y, big, c=5):
    cv.px(x, y, c)
    if big:
        for dx, dy in ((1, 0), (0, 1), (1, 1)): cv.px(x + dx, y + dy, 4)


FAN = [(-12, 70, -0.30, True), (12, 70, 0.30, True), (0, 84, 0.0, False)]


def coro_onda():
    frames = []
    W, H, gy = 110, 104, 98
    nf = 6; rng = random.Random(7)
    parts = [dict(x=rng.uniform(-40, 40), y0=rng.uniform(0, 90), big=rng.random() < 0.3) for _ in range(18)]
    for f in range(nf):
        cv = Cv(W, H, W // 2, gy)
        ph = 2 * math.pi * f / nf
        for (dx, h, ln, dk) in FAN:
            bob = round(math.sin(ph + dx) * 1.0)
            L = figure(cv, dx, h + bob, ln, ph + dx * 0.1, dark=dk)
            cv.comp(L)
        for p in parts:
            y = -((p['y0'] + f * 90 / nf) % 90) - 4
            x = p['x'] - 6 * (-(y) / 90) + 2 * math.sin(ph + p['x'])
            L = cv.new(); dust(L, x, y, p['big']); L.outline(1, conn=4); cv.comp(L)
        g = cv.new(); g.poly([(-30, 0), (-20, -2), (20, -2), (30, 0), (30, 1), (-30, 1)], 2); g.line((-26, 0), (26, 0), 3)
        g.outline(1, conn=4); g.a[cv.oy + 2:, :] = 0
        m = cv.a == 0; cv.a[m] = g.a[m]
        frames.append(cv)
    return frames, P_GOLD


def coro_fim():
    frames = []
    W, H, gy = 120, 112, 104
    rng = random.Random(3)
    for f in range(6):
        cv = Cv(W, H, W // 2, gy)
        d = 0.18 + 0.16 * f
        for (dx, h, ln, dk) in FAN:
            L = figure(cv, dx, h + 2 * f, ln, f * 0.6, dark=dk, holes=0.2, dis=d, rng=random.Random(f * 10 + dx))
            cv.comp(L)
        for k in range(10 + 6 * f):
            x = rng.uniform(-36, 36); y = -rng.uniform(10, 96) - 2 * f
            L = cv.new(); dust(L, x, y, rng.random() < 0.35, 5 if k % 3 else 4); L.outline(1, conn=4); cv.comp(L)
        frames.append(cv)
    return frames, P_GOLD


def coro_lancamento():
    frames = []
    W, H, gy = 60, 70, 64
    rng = random.Random(11)
    for f in range(6):
        cv = Cv(W, H, W // 2, gy)
        # anel de poeira no chão
        r = 4 + 4 * f
        g = cv.new(); g.ring(0, -1, r, max(1, r * 0.22), 3, th=2, a0=180, a1=360)
        g.ring(0, -1, r, max(1, r * 0.22), 2, th=1, a0=0, a1=180); g.outline(1, conn=4); g.a[cv.oy + 2:, :] = 0
        cv.comp(g)
        if f <= 2:
            s_ = cv.new(); rr = 8 - 2 * f
            s_.poly(star_pts(0, -3, 4, rr, max(1.5, rr / 3), 0.4), 4); s_.poly(star_pts(0, -3, 4, rr / 2, 1, 0.4), 6)
            s_.outline(1); cv.comp(s_)
        # coluna de pó subindo em espiral
        for k in range(8 + 5 * f):
            t = rng.random()
            y = -t * (14 + 10 * f) - 2
            x = math.sin(t * 9 + f) * (3 + 6 * t)
            L = cv.new(); dust(L, x, y, rng.random() < 0.4, 5 if k % 2 else 4); L.outline(1, conn=4); cv.comp(L)
        frames.append(cv)
    return frames, P_GOLD


def build():
    anims = [('coro_lancamento', False, coro_lancamento()), ('coro_onda', True, coro_onda()),
             ('coro_fim', False, coro_fim())]
    items = []
    for name, loop, (frs, palette) in anims:
        for i, cv in enumerate(frs):
            img = to_rgba(cv, palette)
            ys, xs = np.nonzero(img[:, :, 3])
            if len(xs) == 0: raise SystemExit(f'quadro vazio: {name}[{i}]')
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            items.append(dict(name=name, i=i, img=img[y0:y1, x0:x1], org=(cv.ox - x0, cv.oy - y0)))
    PW = 512; pad = 1
    order = sorted(range(len(items)), key=lambda k: -items[k]['img'].shape[0])
    x = y = shelf = 0
    for k in order:
        h, w = items[k]['img'].shape[:2]
        if x + w + pad > PW: x = 0; y += shelf + pad; shelf = 0
        items[k]['pos'] = (x + pad, y + pad); x += w + pad; shelf = max(shelf, h)
    PH = 1 << (y + shelf + 2 * pad - 1).bit_length()
    page = np.zeros((PH, PW, 4), np.uint8)
    for it in items:
        (px_, py_), (h, w) = it['pos'], it['img'].shape[:2]
        page[py_:py_ + h, px_:px_ + w] = it['img']
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(page, 'RGBA').save(os.path.join(OUT, 'fx_iskra_0.png'), optimize=True)
    data = {'fps': FPS, 'animacoes': {}}
    for name, loop, _ in anims:
        q = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        data['animacoes'][name] = {'loop': loop, 'quadros': [
            {'pagina': 0, 'rect': [int(it['pos'][0]), int(it['pos'][1]), int(it['img'].shape[1]), int(it['img'].shape[0])],
             'origem': [int(it['org'][0]), int(it['org'][1])]} for it in q]}
    data['notas'] = {
        'coro_lancamento': 'origem no chão, no ponto onde o pé do cajado bate (~0,37 m à frente da origem da Iskra no quadro lancar); pó dourado subindo',
        'coro_onda': 'loop; origem no chão no centro do leque; 3 silhuetas de pó (~84 px a do meio), avança devagar; caixa de acerto sugerida ~44x80 px',
        'coro_fim': 'origem no chão no centro do leque; tocar onde a onda parou (silhuetas se desfazendo em pó)'}
    json.dump(data, open(os.path.join(OUT, 'fx_iskra.json'), 'w'), indent=1, ensure_ascii=False)
    # prévia 4x
    SC = 4; rows = []
    for name, loop, _ in anims:
        its = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        Lm = max(it['org'][0] for it in its); R = max(it['img'].shape[1] - it['org'][0] for it in its)
        T = max(it['org'][1] for it in its); Bm = max(it['img'].shape[0] - it['org'][1] for it in its)
        cw, ch = Lm + R + 4, T + Bm + 4
        row = Image.new('RGBA', ((cw + 2) * len(its) + 2, ch + 12), (24, 20, 34, 255)); d = ImageDraw.Draw(row)
        d.text((2, 0), name, fill=(200, 200, 220, 255))
        for k, it in enumerate(its):
            ox = 2 + k * (cw + 2); gx, gyy = ox + 2 + Lm, 10 + 2 + T
            d.rectangle([ox, 10, ox + cw - 1, 10 + ch - 1], fill=(56, 46, 80, 255))
            d.line([ox, gyy, ox + cw - 1, gyy], fill=(90, 80, 110, 255))
            row.alpha_composite(Image.fromarray(it['img'], 'RGBA'), (gx - it['org'][0], gyy - it['org'][1]))
        rows.append(row)
    Wd = max(r.width for r in rows); Ht = sum(r.height + 2 for r in rows)
    sh = Image.new('RGBA', (Wd, Ht), (16, 13, 24, 255)); yy = 0
    for r in rows: sh.alpha_composite(r, (0, yy)); yy += r.height + 2
    sh.resize((Wd * SC, Ht * SC), Image.NEAREST).convert('RGB').save(os.path.join(PREV, 'folha_fx.png'))
    print('FX OK', page.shape, {n: len(data['animacoes'][n]['quadros']) for n in data['animacoes']})


if __name__ == '__main__':
    build()
