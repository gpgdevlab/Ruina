#!/usr/bin/env python3
"""FX do especial da CALYX ("Frasco Volátil") em pixel art, mesma linguagem do fx_build.py (paleta indexada,
contorno escuro, alfa binário). Arte olhando para a DIREITA.

Saída: /home/ruina/pdm/assets/calyx/pixel/fx_calyx.json + fx_calyx_0.png
Prévia: /home/ruina/work/out/calyx/fx_folha.png (4x) + fx_anim.gif
  frasco_lancamento  — respingo/centelha âmbar na mão no quadro do arremesso (origem = mão)
  frasco_voo (loop)  — frasco girando (8 ângulos) com rastro âmbar atrás (origem = centro do frasco)
  frasco_estilhaco   — vidro estilhaçando + labareda âmbar subindo (origem = ponto do impacto, base das chamas)
"""
import sys, json, math, os, random
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fx_build import Cv, pal, star_pts, shard, to_rgba

OUT = '/home/ruina/pdm/assets/calyx/pixel'
PREV = '/home/ruina/work/out/calyx'
FPS = 15
P = pal('#2a1204', '#7a4a14', '#c88e32', '#b4520a', '#f69a1e', '#ffd46a', '#fff4cc',
        '#1e4a38', '#5ea67a', '#c8f4d2', '#3a2c26', '#6e5a4c')
#        1 contorno  2 latão-esc 3 latão    4 âmbar-esc 5 âmbar    6 âmbar-cl  7 branco
#        8 vidro-esc 9 vidro     10 vidro-br 11 fumaça-esc 12 fumaça


def rot(pts, a, cx=0.0, cy=0.0):
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


def vial(cv, cx, cy, a, glow=True):
    """frasco de ~13 px: corpo de vidro com líquido âmbar, gargalo, rolha/colar de latão. a = rotação (rad)."""
    body = [(-4, -3), (3, -3), (4, -2), (4, 3), (3, 4), (-4, 4), (-5, 3), (-5, -2)]
    neck = [(4, -1.5), (7, -1.5), (7, 1.5), (4, 1.5)]
    cap = [(7, -2.5), (9, -2.5), (9, 2.5), (7, 2.5)]
    liq = [(-4, -1), (3, -1), (3, 3), (-4, 3)]
    L = cv.new()
    L.poly(rot(body, a, cx, cy), 8)
    L.poly(rot(neck, a, cx, cy), 8)
    L.poly(rot(cap, a, cx, cy), 3)
    L.poly(rot(liq, a, cx, cy), 5)
    L.poly(rot([(-3, 0), (1, 0), (1, 2), (-3, 2)], a, cx, cy), 6 if glow else 5)
    L.px(*rot([(-3, -2)], a, cx, cy)[0], 10)         # reflexo no vidro
    L.px(*rot([(8, -2)], a, cx, cy)[0], 6 if glow else 3)
    L.outline(1, conn=8)
    cv.comp(L)


def frasco_voo():
    frames = []
    W, H = 64, 30
    rng = random.Random(11)
    parts = [(rng.uniform(0, 1), rng.uniform(-4, 4), rng.choice((1, 1, 2))) for _ in range(10)]
    for f in range(8):
        cv = Cv(W, H, 44, H // 2)
        back = cv.new()
        # rastro: gotas âmbar e faíscas que ficam para trás (esquerda), afinando
        for (o, yy, sz) in parts:
            u = (o + f / 8) % 1.0
            x = -9 - u * 30
            y = yy * (0.5 + u) + 2.5 * math.sin(u * 6 + o * 9)
            c = 7 if u < 0.15 else (6 if u < 0.4 else (5 if u < 0.7 else 4))
            back.rect(x, y, sz, sz if u < 0.6 else 1, c)
        # fita contínua do rastro (onda)
        for x in range(-22, -6):
            u = (-6 - x) / 16
            y = round(1.5 * math.sin(x * 0.5 + f * 0.8) * u)
            back.px(x, y, 6 if u < 0.5 else 5)
            if u < 0.4: back.px(x, y + 1, 5)
        back.outline(1, conn=4)
        cv.comp(back)
        vial(cv, 0, 0, -f * math.pi / 4 + 0.3)
        if f % 4 == 0:            # brilho piscando
            cv.px(3, -8, 7); cv.px(2, -8, 6); cv.px(4, -8, 6); cv.px(3, -9, 6); cv.px(3, -7, 6)
        frames.append(cv)
    return frames


def frasco_lancamento():
    frames = []
    rng = random.Random(5)
    drops = [(rng.uniform(-0.9, 0.7), rng.uniform(3, 11)) for _ in range(9)]
    for f in range(5):
        cv = Cv(40, 36, 16, 18)
        L = cv.new()
        t = (f + 1) / 5
        if f < 3:
            r = (3, 7, 9)[f]
            L.poly(star_pts(0, 0, 6, r, r * 0.45, f * 0.4, dirx=0.6), 5)
            L.poly(star_pts(0, 0, 6, r * 0.6, r * 0.3, f * 0.4 + 0.3, dirx=0.6), 6)
            L.disc(0, 0, max(1, r // 3), 7)
        else:
            L.ring(0, 0, 9 + f, 8 + f, 4, gaps=lambda g: (g // 30) % 2 == 1)
        for ang, d in drops:
            dd = d * (0.4 + t * 1.2)
            x, y = math.cos(ang) * dd + 2, math.sin(ang) * dd + t * t * 4
            c = 7 if f < 2 else (6 if f < 4 else 4)
            L.rect(x, y, 2 if f < 3 else 1, 2 if f < 2 else 1, c)
        L.outline(1, conn=8)
        cv.comp(L)
        frames.append(cv)
    return frames


def flame(cv, x, h, w, ph, cols=(4, 5, 6, 7)):
    """língua de fogo vertical (base em y=0, sobe), ondulando."""
    for k, c in enumerate(cols):
        s = 1 - k * 0.24
        hh = h * s; ww = w * s
        pts = []
        n = 10
        for i in range(n + 1):
            u = i / n
            yy = -u * hh
            wob = 1.6 * math.sin(u * 5 + ph) * u
            pts.append((x + wob + ww * (1 - u) ** 0.8, yy))
        for i in range(n, -1, -1):
            u = i / n
            yy = -u * hh
            wob = 1.6 * math.sin(u * 5 + ph) * u
            pts.append((x + wob - ww * (1 - u) ** 0.8, yy))
        cv.poly(pts, c)


def frasco_estilhaco():
    frames = []
    rng = random.Random(21)
    shards = [(rng.uniform(-math.pi, 0.2), rng.uniform(5, 9), rng.uniform(2, 4), rng.choice((8, 9, 10))) for _ in range(12)]
    embers = [(rng.uniform(-14, 14), rng.uniform(0, 1)) for _ in range(12)]
    for f in range(10):
        cv = Cv(72, 72, 36, 60)          # origem: ponto do impacto (base das chamas)
        smoke = cv.new(); fire = cv.new(); glass = cv.new()
        if f == 0:
            fire.poly(star_pts(0, -6, 8, 10, 4, 0.2), 6)
            fire.poly(star_pts(0, -6, 8, 6, 3, 0.6), 7)
        elif f == 1:
            fire.poly(star_pts(0, -8, 9, 16, 6, 0.1, rng, 0.2), 5)
            fire.poly(star_pts(0, -8, 9, 10, 4, 0.5), 6)
            fire.disc(0, -8, 3, 7)
        else:
            g = (f - 2) / 7.0                    # 0..1 vida das chamas
            hmax = 34 * math.sin(math.pi * min(1.0, g * 1.25 + 0.15)) + 6
            for i, (dx, w) in enumerate(((-9, 6), (0, 8), (8, 6), (-15, 3.5), (15, 3.5))):
                hh = hmax * (1.0 if i == 1 else (0.75 if i < 3 else 0.45)) * (1 - 0.3 * g * (i % 2))
                cols = (4, 5, 6, 7) if g < 0.5 else ((4, 5, 6) if g < 0.8 else (4, 5))
                flame(fire, dx, hh, w * (1 - 0.35 * g), f * 1.3 + i * 2.1, cols)
            # fumaça subindo no fim
            if g > 0.3:
                for k in range(3):
                    yy = -hmax - 6 - (g - 0.3) * 30 - k * 7
                    smoke.disc(-6 + k * 6 + 3 * math.sin(f + k), yy, 3 + k + int(g * 3), 12 if k % 2 else 11)
            # brasas voando
            for ex, eo in embers:
                u = (eo + g) % 1.0
                if u < g + 0.2:
                    fire.px(ex * (0.6 + u), -8 - u * 46, 7 if u < 0.4 else 6)
        # cacos de vidro voando em arco
        if f >= 1:
            t = f / 9
            for ang, sp, ln, c in shards:
                d = sp * (1 + f * 1.3)
                x = math.cos(ang) * d; y = -8 + math.sin(ang) * d + 9 * t * t * f * 0.35
                if f < 8 or (ang * 10) % 2 < 1:
                    shard(glass, x, y, ang + f * 0.7, ln, c, 1)
        smoke.outline(1, conn=4); cv.comp(smoke)
        fire.outline(1, conn=8); cv.comp(fire)
        glass.outline(1, conn=4); cv.comp(glass)
        frames.append(cv)
    return frames


def build():
    anims = [('frasco_lancamento', False, frasco_lancamento()),
             ('frasco_voo', True, frasco_voo()),
             ('frasco_estilhaco', False, frasco_estilhaco())]
    items = []
    for name, loop, frs in anims:
        for i, cv in enumerate(frs):
            img = to_rgba(cv, P)
            ys, xs = np.nonzero(img[:, :, 3])
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            items.append(dict(name=name, i=i, img=img[y0:y1, x0:x1], org=(cv.ox - x0, cv.oy - y0)))
    PW = 256; pad = 1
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
    Image.fromarray(page, 'RGBA').save(os.path.join(OUT, 'fx_calyx_0.png'), optimize=True)
    data = {'fps': FPS, 'animacoes': {}}
    for name, loop, frs in anims:
        q = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        data['animacoes'][name] = {'loop': loop, 'quadros': [
            {'pagina': 0, 'rect': [int(t['pos'][0]), int(t['pos'][1]), int(t['img'].shape[1]), int(t['img'].shape[0])],
             'origem': [int(t['org'][0]), int(t['org'][1])]} for t in q]}
    data['notas'] = {'frasco_voo': 'origem no centro do frasco; gira 45 graus por quadro; rastro para a esquerda (atrás)',
                     'frasco_lancamento': 'origem na mão de vidro no quadro lancar do special',
                     'frasco_estilhaco': 'origem no ponto do impacto = base das chamas (use o chão ou o ponto atingido)'}
    json.dump(data, open(os.path.join(OUT, 'fx_calyx.json'), 'w'), indent=1, ensure_ascii=False)
    # prévia
    S = 4; cols = max(len(f) for _, _, f in anims)
    cw, ch = 76, 76
    im = Image.new('RGBA', (cols * cw * S, len(anims) * ch * S), (40, 34, 56, 255))
    for r, (name, loop, frs) in enumerate(anims):
        for c, cv in enumerate(frs):
            t = Image.fromarray(to_rgba(cv, P), 'RGBA').resize((cv.w * S, cv.h * S), Image.NEAREST)
            im.alpha_composite(t, (c * cw * S, r * ch * S))
    im.save(os.path.join(PREV, 'fx_folha.png'))
    print('FX OK', page.shape)


if __name__ == '__main__':
    build()
