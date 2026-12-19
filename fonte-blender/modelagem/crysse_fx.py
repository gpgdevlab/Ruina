#!/usr/bin/env python3
"""FX do especial da CRYSSE ("Coroa de Gelo") em pixel art, na linguagem de fx_build.py (usa as classes de lá).

Saída: /home/ruina/pdm/assets/crysse/pixel/fx_crysse.json + fx_crysse_0.png ; prévia out/crysse/folha_fx.png
Animações (arte olhando para a direita, alfa binário, contorno 1 px):
  geada_lancamento  gelo cobrindo o chão em volta da lâmina cravada (origem: ponto do chão onde a lâmina entra)
  geada_pilar       pilar de cristais irrompendo do chão, ~80 px, fica parado (origem: chão, centro do pilar)
  geada_fim         pilar estilhaçando (origem: chão, centro do pilar)
  geada_nevasca     (opcional, loop) neve leve de cristais caindo para a vitória (origem: chão sob a lutadora)
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/ruina/work/scripts")
from fx_build import Cv, pal, star_pts, shard, to_rgba

OUT = "/home/ruina/pdm/assets/crysse/pixel"
PREV = "/home/ruina/work/out/crysse"
FPS = 15
P_ICE = pal('#081634', '#1d4a96', '#3c84d4', '#7cc6f6', '#c8eeff', '#ffffff', '#24385e', '#8ea8cc', '#4a6a9a')
#            1 contorno 2 azul-esc  3 azul      4 azul-cl  5 gelo     6 branco   7 chão-esc 8 geada    9 geada-esc


def spike(cv, x, w, h, lean, rng, glint=0):
    """um prisma de gelo 2D: faceta esquerda clara, direita escura, aresta branca, contorno próprio."""
    L = cv.new()
    if h < 2: return L
    tipx = x + lean * h
    shl = (x - w / 2 + lean * h * 0.72, -h * 0.74)
    shr = (x + w / 2 + lean * h * 0.70, -h * 0.70)
    L.poly([(x - w / 2, 0), (x + w / 2, 0), shr, (tipx, -h), shl], 3)
    L.poly([(x + w * 0.12, 0), (x + w / 2, 0), shr, (tipx, -h)], 2)
    L.poly([(x - w / 2, 0), (x - w * 0.15, 0), (tipx - 0.5, -h + 1), shl], 4)
    L.line((x - w * 0.02, -1), (tipx, -h + 1), 5)
    for k in range(3):                       # veios brancos do miolo
        t = rng.uniform(0.15, 0.6)
        L.px(x + lean * h * t - w * 0.15, -h * t, 6)
    if glint:
        gy = -h * (0.2 + 0.6 * ((glint * 0.37) % 1.0))
        L.px(x - w * 0.25 + lean * (-gy), gy, 6); L.px(x - w * 0.25 + lean * (-gy), gy - 1, 6)
    L.px(tipx, -h + 1, 6)
    L.outline(1, conn=4)
    return L


def frost_ground(cv, half, rng, density=0.6, hmax=5):
    """crosta de geada no chão: faixa irregular + espinhos pequenos."""
    L = cv.new()
    if half < 1: return L
    L.poly([(-half, 0), (-half * 0.6, -2), (0, -3), (half * 0.6, -2), (half, 0), (half, 1), (-half, 1)], 8)
    L.line((-half + 1, 0), (half - 1, 0), 9)
    for i in range(int(half * density)):
        xx = rng.uniform(-half * 0.9, half * 0.9)
        hh = rng.uniform(2, hmax) * (1 - abs(xx) / half * 0.6)
        L.comp(spike(L, xx, 2, hh, rng.uniform(-0.3, 0.3), rng))
    L.outline(1, conn=4)
    L.a[cv.oy + 2:, :] = 0
    return L


PILLAR = [  # (x, largura, altura final, inclinação) — de trás para a frente
    (-12, 8, 46, -0.20), (11, 8, 52, 0.22), (-5, 10, 70, -0.07), (6, 10, 62, 0.10), (0, 13, 82, 0.0),
    (-17, 6, 26, -0.45), (16, 6, 30, 0.45), (-8, 5, 18, -0.6), (9, 5, 20, 0.55)]


def pillar(cv, scale, rng, glint=0, crack=False):
    for k, (x, w, h, ln) in enumerate(PILLAR):
        s = min(1.0, scale * (1.0 + 0.12 * (k % 3)))
        cv.comp(spike(cv, x * (0.6 + 0.4 * min(1, scale)), w, h * s, ln, random.Random(30 + k), glint=(glint + k) if glint else 0))
    if crack:   # rachaduras brancas no pilar (antes de estilhaçar)
        for k in range(6):
            y = -rng.uniform(10, 70); x = rng.uniform(-6, 6)
            cv.line((x, y), (x + rng.uniform(-6, 6), y - rng.uniform(4, 9)), 6)


def geada_pilar():
    frames = []
    W, H, gy = 64, 100, 94
    curve = [0.22, 0.62, 1.10, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    for f, sc in enumerate(curve):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(70 + f)
        cv.comp(frost_ground(cv, 22 + 3 * min(f, 3), random.Random(5), 0.5, 4))
        pillar(cv, sc, rng, glint=f if f >= 3 else 0)
        if f == 0:   # estalo do chão rachando
            s = cv.new(); s.poly(star_pts(0, -6, 6, 14, 4, 0.2, random.Random(2), 0.3), 5)
            s.poly(star_pts(0, -6, 6, 7, 2, 0.2), 6); s.outline(1); cv.comp(s)
            cv.comp(pillar_only(cv, sc))
        if f == 2:   # lascas de gelo subindo com o pilar
            S = cv.new()
            for k in range(7):
                a = math.radians(rng.uniform(200, 340)); d = rng.uniform(18, 28)
                chip(S, d * math.cos(a), -62 + d * math.sin(a), a, 3, 4)
            S.outline(1, conn=4); cv.comp(S)
        if f >= 3 and f % 2 == 1:   # cintilação
            for k in range(3):
                cv.px(rng.uniform(-14, 14), -rng.uniform(10, 76), 6)
        frames.append(cv)
    return frames, P_ICE


def pillar_only(cv, sc):
    L = cv.new()
    for k, (x, w, h, ln) in enumerate(PILLAR[:5]):
        L.comp(spike(L, x * 0.6, w, h * sc, ln, random.Random(30 + k)))
    return L


def chip(cv, x, y, ang, ln, c):
    """lasca de gelo facetada (losango alongado) com meio claro."""
    ln = max(2, ln); ca, sa = math.cos(ang), math.sin(ang); w = max(1.2, ln * 0.38)
    pts = [(x + ca * ln, y + sa * ln), (x - sa * w, y + ca * w), (x - ca * ln * 0.6, y - sa * ln * 0.6), (x + sa * w, y - ca * w)]
    cv.poly(pts, c)
    cv.line((x - ca * ln * 0.3, y - sa * ln * 0.3), (x + ca * ln * 0.6, y + sa * ln * 0.6), 6 if c != 6 else 5)


def geada_fim():
    frames = []
    W, H, gy = 96, 104, 96
    prng = random.Random(8)
    shards_ = []
    for k, (x, w, h, ln) in enumerate(PILLAR):
        for i in range(4 if h > 40 else 2):
            hh = prng.uniform(6, h)
            shards_.append(dict(x=x + ln * hh, y=-hh, vx=prng.uniform(-3.4, 3.4) + 0.4 * (x / 10), vy=prng.uniform(-4.0, -0.5),
                                a=prng.uniform(0, 3.14), va=prng.uniform(-0.9, 0.9), ln=prng.choice((3, 4, 5, 6)), c=prng.choice((4, 5, 3))))
    nf = 8
    for f in range(nf):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(90 + f)
        if f == 0:
            pillar(cv, 1.0, rng, crack=True)
        elif f == 1:
            pillar(cv, 0.92, rng, crack=True)
            s = cv.new(); s.poly(star_pts(0, -44, 8, 30, 9, 0.1, random.Random(4), 0.35), 5)
            s.poly(star_pts(0, -44, 8, 15, 5, 0.1), 6); s.outline(1); cv.comp(s)
        else:
            t = f - 1.2
            stub = cv.new()
            if f < 6:
                for k, (x, w, h, ln) in enumerate(PILLAR[:5]):
                    stub.comp(spike(stub, x * 0.6, w, max(0, 14 - 3 * (f - 2)), ln * 0.5, random.Random(k)))
            cv.comp(frost_ground(cv, max(4, 24 - 3 * (f - 2)), random.Random(5), 0.4, 3))
            cv.comp(stub)
            S = cv.new()
            for sd in shards_:
                x = sd['x'] + sd['vx'] * t; y = sd['y'] + sd['vy'] * t + 1.0 * t * t
                if y > -1: y = -1
                if f >= 6 and sd['c'] == 3: continue
                chip(S, x, y, sd['a'] + sd['va'] * t, sd['ln'] - (2 if f >= 6 else 0), sd['c'])
            S.outline(1, conn=4)
            cv.comp(S)
        frames.append(cv)
    return frames, P_ICE


def geada_lancamento():
    frames = []
    W, H, gy = 80, 30, 24
    widths = [6, 14, 22, 30, 34, 36]
    for f, wd in enumerate(widths):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(40 + f)
        cv.comp(frost_ground(cv, wd, random.Random(12), 0.55, 3 + min(f, 3)))
        if f <= 2:   # brilho do impacto da lâmina
            s = cv.new(); r = 9 - 2 * f
            s.poly(star_pts(0, -3, 5, r, max(1.5, r / 3), 0.3, random.Random(1), 0.3), 5)
            s.poly(star_pts(0, -3, 5, r / 2, 1, 0.3), 6); s.outline(1); cv.comp(s)
        for k in range(2 + f):   # cristais de geada saltando
            x = rng.uniform(-wd, wd); y = -rng.uniform(4, 10)
            cv.px(x, y, 6 if k % 2 else 5)
        frames.append(cv)
    return frames, P_ICE


def flake(cv, x, y, big, c):
    cv.px(x, y, 6)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        cv.px(x + dx, y + dy, c)
    if big:
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            cv.px(x + dx, y + dy, 4)


def geada_nevasca():
    frames = []
    W, H, gy = 120, 150, 146
    nf = 8; rng = random.Random(3)
    flakes = [dict(x=rng.uniform(-56, 56), y0=rng.uniform(0, 140), big=rng.random() < 0.35, ph=rng.uniform(0, 6.28))
              for _ in range(22)]
    for f in range(nf):
        cv = Cv(W, H, W // 2, gy)
        for fl in flakes:
            y = -((fl['y0'] - f * 140 / nf) % 140) - 4      # cai 140 px por volta do loop
            x = fl['x'] + 3 * math.sin(fl['ph'] + f * 0.785)
            L = cv.new(); flake(L, x, y, fl['big'], 5); L.outline(1, conn=4); cv.comp(L)
        frames.append(cv)
    return frames, P_ICE


def build():
    anims = [('geada_lancamento', False, geada_lancamento()), ('geada_pilar', False, geada_pilar()),
             ('geada_fim', False, geada_fim()), ('geada_nevasca', True, geada_nevasca())]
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
    Image.fromarray(page, 'RGBA').save(os.path.join(OUT, 'fx_crysse_0.png'), optimize=True)
    data = {'fps': FPS, 'animacoes': {}}
    for name, loop, _ in anims:
        q = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        data['animacoes'][name] = {'loop': loop, 'quadros': [
            {'pagina': 0, 'rect': [int(it['pos'][0]), int(it['pos'][1]), int(it['img'].shape[1]), int(it['img'].shape[0])],
             'origem': [int(it['org'][0]), int(it['org'][1])]} for it in q]}
    data['notas'] = {
        'geada_lancamento': 'origem no chão, no ponto onde a lâmina crava (~1,0 m à frente da origem da Crysse no quadro lancar)',
        'geada_pilar': 'origem no chão no centro do pilar; quadros 0-2 crescem (o 2 é o pico), 3-8 parado (~82 px de alto, ~40 px de largura)',
        'geada_fim': 'origem no chão no centro do pilar; tocar depois de geada_pilar',
        'geada_nevasca': 'opcional, loop, para a vitória: origem no chão sob a lutadora (~120x150 px)'}
    json.dump(data, open(os.path.join(OUT, 'fx_crysse.json'), 'w'), indent=1, ensure_ascii=False)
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
