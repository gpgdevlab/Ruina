#!/usr/bin/env python3
"""FX do especial da VESSRA ("Redemoinho de Areia") em pixel art, na linguagem de fx_build.py (estrutura de crysse_fx.py).

Saída: /home/ruina/pdm/assets/vessra/pixel/fx_vessra.json + fx_vessra_0.png ; prévia out/vessra/folha_fx.png
Animações (arte olhando para a direita, alfa binário, contorno 1 px):
  duna_lancamento  areia levantando em volta da adaga cravada (origem: ponto do chão onde a adaga entra)
  duna_pilar       redemoinho de areia irrompendo do chão e girando, ~82 px (origem: chão, centro)
  duna_fim         redemoinho se desfazendo, areia caindo (origem: chão, centro)
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/ruina/work/scripts")
from fx_build import Cv, pal, star_pts, to_rgba

OUT = "/home/ruina/pdm/assets/vessra/pixel"
PREV = "/home/ruina/work/out/vessra"
FPS = 15
P_SAND = pal('#2a160a', '#6e4622', '#b0824a', '#dcb478', '#f6e2b4', '#fff6dc', '#4e3018', '#c89a5e', '#8a5c30')
#             1 contorno 2 ocre-esc  3 areia    4 areia-cl 5 pálido   6 brilho   7 marrom   8 areia-m  9 ocre


def wob(y, ph):
    return 2.6 * math.sin(y * 0.075 + ph) + 1.2 * math.sin(y * 0.19 - 1.7 * ph)


def funnel(cv, h, ph, rng, top_w=46, base_w=10, frac_top=1.0):
    """redemoinho: funil que alarga para cima, corpo de areia com faixas em espiral (frente clara, trás escura)."""
    L = cv.new()
    if h < 3: return L
    n = max(4, int(h / 3))
    def wd(y): return base_w + (top_w - base_w) * (y / 82.0) ** 1.25
    left = [(-wd(y) / 2 + wob(y, ph), -y) for y in np.linspace(0, h, n)]
    right = [(wd(y) / 2 + wob(y, ph), -y) for y in np.linspace(h, 0, n)]
    # topo esgarçado (tufos)
    top = []
    for k in range(7):
        t = k / 6.0; x = -wd(h) / 2 + wd(h) * t + wob(h, ph)
        top.append((x, -h - (3 + 3 * math.sin(k * 2.1 + ph * 2)) * (k % 2) * frac_top))
    L.poly(left + top + right, 3)
    # faixas em espiral
    for k in range(6):
        prev = None
        for y in np.arange(1, h, 1.0):
            a = 2 * math.pi * (y / 26.0 + k / 6.0) + ph * 1.6
            x = math.sin(a) * wd(y) / 2 * 0.92 + wob(y, ph)
            front = math.cos(a) > 0
            c = (5 if math.cos(a) > 0.7 else 4) if front else 2
            if prev is not None and abs(prev[0] - x) < 4:
                L.line(prev, (x, -y), c)
            prev = (x, -y)
    # sombra no lado direito-baixo, base escura
    for y in np.arange(0, h, 2.0):
        L.px(wd(y) / 2 + wob(y, ph) - 1, -y, 9)
    L.outline(1, conn=4)
    return L


def dust_base(cv, half, rng, hh=6):
    """nuvem de poeira rente ao chão."""
    L = cv.new()
    if half < 2: return L
    pts = []
    for k in range(13):
        t = k / 12.0; x = -half + 2 * half * t
        pts.append((x, -hh * math.sin(math.pi * t) * (0.7 + 0.3 * rng.random()) - 1))
    pts += [(half, 1), (-half, 1)]
    L.poly(pts, 8)
    for k in range(int(half / 2)):
        x = rng.uniform(-half * 0.8, half * 0.8); L.px(x, -rng.uniform(1, hh * 0.7), 4)
    L.line((-half + 1, 0), (half - 1, 0), 2)
    L.outline(1, conn=4)
    L.a[cv.oy + 2:, :] = 0
    return L


def grains(cv, n, rng, xr, yr, cols=(4, 5, 2)):
    for k in range(n):
        cv.px(rng.uniform(*xr), rng.uniform(*yr), rng.choice(cols))


def pebble(cv, x, y, c=7):
    cv.px(x, y, c); cv.px(x + 1, y, c); cv.px(x, y - 1, 9)


def duna_pilar():
    frames = []
    W, H, gy = 80, 104, 96
    hs = [34, 66, 84, 82, 83, 82, 84, 82]
    for f, h in enumerate(hs):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(70 + f); ph = f * 0.9
        cv.comp(dust_base(cv, 22 + 2 * min(f, 3), random.Random(5 + f % 2), 6))
        cv.comp(funnel(cv, h, ph, rng, frac_top=1.0 if f >= 2 else 0.4))
        # pedrinhas e grãos orbitando
        S = cv.new()
        for k in range(5):
            a = 2 * math.pi * (k / 5.0) + ph * 1.3; yy = 12 + k * 14
            r = 6 + 20 * (yy / 82.0) ** 1.25
            if yy < h: pebble(S, math.sin(a) * (r + 4), -yy, 7 if math.cos(a) > 0 else 2)
        S.outline(1, conn=4); cv.comp(S)
        grains(cv, 10, rng, (-30, 30), (-h - 6, -4))
        frames.append(cv)
    return frames, P_SAND


def duna_fim():
    frames = []
    W, H, gy = 96, 104, 96
    prng = random.Random(8)
    falls = [dict(x=prng.uniform(-24, 24), y=-prng.uniform(20, 86), vx=prng.uniform(-2.2, 2.2), c=prng.choice((3, 4, 8, 5)),
                  big=prng.random() < 0.4) for _ in range(46)]
    for f in range(7):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(90 + f)
        h = max(0, 82 - 20 * f)
        if h > 6:
            cv.comp(funnel(cv, h, 6.3 + f * 1.1, rng, top_w=46 + 8 * f, base_w=10 + 2 * f, frac_top=1.0))
        cv.comp(dust_base(cv, max(6, 26 - 2 * f), random.Random(5), max(2, 7 - f)))
        S = cv.new(); t = f + 0.5
        for g in falls:
            y = g['y'] + 0.9 * t * t + 1.5 * t
            if y > -1: y = -1
            if y > -h * 0.9 and h > 6: continue
            x = g['x'] * (1 + 0.15 * t) + g['vx'] * t
            S.px(x, y, g['c'])
            if g['big']: S.px(x, y - 1, g['c']); S.px(x + 1, y, 2)
        S.outline(1, conn=4); cv.comp(S)
        frames.append(cv)
    return frames, P_SAND


def duna_lancamento():
    frames = []
    W, H, gy = 72, 40, 34
    for f in range(6):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(40 + f)
        cv.comp(dust_base(cv, 6 + 5 * f, random.Random(12 + f), 3 + min(f, 4)))
        if f <= 2:   # estalo da adaga entrando
            s = cv.new(); r = 8 - 2 * f
            s.poly(star_pts(0, -2, 5, r, max(1.5, r / 3), 0.3, random.Random(1), 0.3), 5)
            s.poly(star_pts(0, -2, 5, r / 2, 1, 0.3), 6); s.outline(1); cv.comp(s)
        S = cv.new()
        for k in range(4 + 2 * f):   # areia espirrando para cima/fora
            a = math.radians(rng.uniform(200, 340)); d = 3 + 4 * f * rng.uniform(0.6, 1.0)
            x, y = d * math.cos(a) * 1.4, -2 + d * math.sin(a) + 0.4 * f * f
            S.px(x, min(y, -1), rng.choice((3, 4, 5)))
            if k % 3 == 0: pebble(S, x * 0.8, min(y * 0.8, -1))
        S.outline(1, conn=4); cv.comp(S)
        frames.append(cv)
    return frames, P_SAND


def build():
    anims = [('duna_lancamento', False, duna_lancamento()), ('duna_pilar', False, duna_pilar()),
             ('duna_fim', False, duna_fim())]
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
    Image.fromarray(page, 'RGBA').save(os.path.join(OUT, 'fx_vessra_0.png'), optimize=True)
    data = {'fps': FPS, 'animacoes': {}}
    for name, loop, _ in anims:
        q = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        data['animacoes'][name] = {'loop': loop, 'quadros': [
            {'pagina': 0, 'rect': [int(it['pos'][0]), int(it['pos'][1]), int(it['img'].shape[1]), int(it['img'].shape[0])],
             'origem': [int(it['org'][0]), int(it['org'][1])]} for it in q]}
    data['notas'] = {
        'duna_lancamento': 'origem no chão, no ponto onde a adaga crava (~0,55 m à frente da origem da Vessra no quadro lancar)',
        'duna_pilar': 'origem no chão no centro do redemoinho; quadros 0-1 crescem, 2-7 girando no pico (~82 px de alto, ~46 px de largura no topo)',
        'duna_fim': 'origem no chão no centro do redemoinho; tocar depois de duna_pilar (areia caindo)'}
    json.dump(data, open(os.path.join(OUT, 'fx_vessra.json'), 'w'), indent=1, ensure_ascii=False)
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
