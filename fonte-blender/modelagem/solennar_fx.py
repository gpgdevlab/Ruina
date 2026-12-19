#!/usr/bin/env python3
"""FX do especial do SOLENNAR ("Trono de Estilhaços") em pixel art, na linguagem de fx_build.py (usa as classes de lá).

Saída: /home/ruina/pdm/assets/solennar/pixel/fx_solennar.json + fx_solennar_0.png ; prévia out/solennar/folha_fx.png
Animações (arte olhando para a direita, alfa binário, contorno 1 px):
  estilhaco_lancamento  o punho fecha no chão: fenda violeta que corre pelo chão + lascas de obsidiana saltando
                        (origem: ponto do chão sob o punho)
  estilhaco_pilar       um TRONO de lâminas de obsidiana rachada com miolo de cristal violeta irrompe do chão:
                        lâminas largas em leque, a do meio com um VÃO em ponta (a peça que falta da coroa),
                        ~96 px; quadros 0–2 crescem, 3–8 parado cintilando (origem: chão, centro)
  estilhaco_fim         o trono se parte: lâminas tombam em lascas e pó violeta (origem: chão, centro)
  ruina_vitoria         (loop, vitória) lascas de cristal e brasas violeta subindo devagar em volta dele
                        (origem: chão sob o Solennar)
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/ruina/work/scripts")
from fx_build import Cv, pal, star_pts, to_rgba

OUT = "/home/ruina/pdm/assets/solennar/pixel"
PREV = "/home/ruina/work/out/solennar"
FPS = 15
P_OBS = pal('#05030c', '#141428', '#272a4a', '#4a4f7a', '#5c2bb0', '#9a5cf2', '#d6b4ff', '#fbf2ff',
            '#1a1030', '#7a3ad8')
#            1 contorno 2 obsid-esc 3 obsid    4 brilho   5 violeta  6 vio-cl   7 lilás    8 branco
#            9 chão-esc 10 fenda


def blade(cv, x, w, h, lean, rng, glow=0, notch=False):
    """lâmina de obsidiana 2D: faceta da esquerda (luz) mais clara, direita escura, miolo de cristal violeta
    subindo pelo meio, aresta com brilho de vidro; notch = ponta partida em V (o vão da coroa)."""
    L = cv.new()
    if h < 2: return L
    tipx = x + lean * h
    shl = (x - w / 2 + lean * h * 0.70, -h * 0.70)
    shr = (x + w / 2 + lean * h * 0.68, -h * 0.66)
    if notch:
        tl = (tipx - w * 0.30, -h); tr = (tipx + w * 0.26, -h * 0.97); v = (tipx - 0.5, -h * 0.80)
        L.poly([(x - w / 2, 0), (x + w / 2, 0), shr, tr, v, tl, shl], 3)
        L.poly([(x + w * 0.10, 0), (x + w / 2, 0), shr, tr, v], 2)
        L.line(v, tl, 4); L.line(v, tr, 6)
    else:
        L.poly([(x - w / 2, 0), (x + w / 2, 0), shr, (tipx, -h), shl], 3)
        L.poly([(x + w * 0.10, 0), (x + w / 2, 0), shr, (tipx, -h)], 2)
        L.line((x - w * 0.5 + 1, -1), shl, 4); L.line(shl, (tipx, -h), 7)
    # miolo de cristal: veio que sobe pelo centro, com lascas laterais (rachadura acesa)
    top = 0.78 if notch else 0.9
    pts = []
    for k in range(7):
        t = k / 6.0 * top
        pts.append((x + lean * h * t + rng.uniform(-0.8, 0.8) * w * 0.12, -h * t))
    for a, b in zip(pts, pts[1:]):
        L.line(a, b, 5, w=2 if w >= 9 else 1)
    for a, b in zip(pts[1:-2], pts[2:-1]):
        L.line(a, b, 6)
    for k in range(1, 6, 2):
        a = pts[k]; d = rng.choice((-1, 1))
        L.line(a, (a[0] + d * w * 0.3, a[1] - rng.uniform(2, 5)), 5)
    for k in range(2, 6):
        if rng.random() < 0.6: L.px(pts[k][0], pts[k][1], 6)
    if glow:
        g = pts[1 + (glow % 5)]
        L.px(g[0], g[1], 8); L.px(g[0], g[1] - 1, 7); L.px(g[0] + 1, g[1], 7)
    L.px(tipx if not notch else tipx - w * 0.3, -h + 1, 7)
    L.outline(1, conn=4)
    return L


def crack_ground(cv, half, rng, glow=True):
    """fenda no chão: crosta escura irregular + rachadura violeta ramificada."""
    L = cv.new()
    if half < 1: return L
    L.poly([(-half, 1), (-half * 0.7, -1), (-half * 0.2, -2), (half * 0.3, -2), (half * 0.75, -1), (half, 1)], 9)
    x = -half + 1; y = 0
    while x < half - 1:
        nx = min(half - 1, x + rng.uniform(2, 5)); ny = rng.choice((-1, 0, 0))
        L.line((x, y), (nx, ny), 10 if glow else 2); x, y = nx, ny
    for k in range(int(half / 5)):
        bx = rng.uniform(-half * 0.8, half * 0.8)
        L.line((bx, 0), (bx + rng.uniform(-3, 3), -rng.uniform(1, 3)), 5 if glow else 2)
    L.outline(1, conn=4)
    L.a[cv.oy + 2:, :] = 0
    return L


THRONE = [  # (x, largura, altura final, inclinação, entalhe) — de trás para a frente
    (-15, 10, 54, -0.26, False), (15, 10, 58, 0.26, False), (-7, 12, 80, -0.10, False), (8, 12, 76, 0.11, False),
    (0, 16, 98, 0.0, True), (-21, 7, 30, -0.50, False), (21, 7, 34, 0.48, False), (-11, 6, 20, -0.7, False),
    (12, 6, 22, 0.65, False)]


def throne(cv, scale, rng, glint=0, crack=False):
    for k, (x, w, h, ln, nt) in enumerate(THRONE):
        s = min(1.0, scale * (1.0 + 0.12 * (k % 3)))
        cv.comp(blade(cv, x * (0.6 + 0.4 * min(1, scale)), w, h * s, ln, random.Random(30 + k),
                      glow=(glint + k) if glint else 0, notch=nt and s > 0.7))
    if crack:
        for k in range(7):
            y = -rng.uniform(10, 86); x = rng.uniform(-7, 7)
            cv.line((x, y), (x + rng.uniform(-7, 7), y - rng.uniform(4, 9)), 7)


def chip(cv, x, y, ang, ln, c, core=5):
    ln = max(2, ln); ca, sa = math.cos(ang), math.sin(ang); w = max(1.2, ln * 0.4)
    pts = [(x + ca * ln, y + sa * ln), (x - sa * w, y + ca * w), (x - ca * ln * 0.6, y - sa * ln * 0.6), (x + sa * w, y - ca * w)]
    cv.poly(pts, c)
    cv.line((x - ca * ln * 0.3, y - sa * ln * 0.3), (x + ca * ln * 0.5, y + sa * ln * 0.5), core)


def estilhaco_pilar():
    frames = []
    W, H, gy = 72, 112, 106
    curve = [0.20, 0.60, 1.10, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    for f, sc in enumerate(curve):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(70 + f)
        cv.comp(crack_ground(cv, 24 + 3 * min(f, 3), random.Random(5)))
        throne(cv, sc, rng, glint=f if f >= 3 else 0)
        if f == 0:   # estouro de luz na fenda
            s = cv.new(); s.poly(star_pts(0, -6, 6, 15, 4, 0.2, random.Random(2), 0.3), 6)
            s.poly(star_pts(0, -6, 6, 8, 2, 0.2), 8); s.outline(1); cv.comp(s)
        if f == 2:   # lascas subindo com o trono
            S = cv.new()
            for k in range(8):
                a = math.radians(rng.uniform(200, 340)); d = rng.uniform(20, 32)
                chip(S, d * math.cos(a), -74 + d * math.sin(a), a, 3, 3)
            S.outline(1, conn=4); cv.comp(S)
        if f >= 3 and f % 2 == 1:   # cintilação
            for k in range(3):
                cv.px(rng.uniform(-16, 16), -rng.uniform(10, 90), 8)
        frames.append(cv)
    return frames, P_OBS


def estilhaco_fim():
    frames = []
    W, H, gy = 104, 118, 110
    prng = random.Random(8)
    sh = []
    for k, (x, w, h, ln, nt) in enumerate(THRONE):
        for i in range(4 if h > 40 else 2):
            hh = prng.uniform(6, h)
            sh.append(dict(x=x + ln * hh, y=-hh, vx=prng.uniform(-3.6, 3.6) + 0.4 * (x / 10), vy=prng.uniform(-4.0, -0.5),
                           a=prng.uniform(0, 3.14), va=prng.uniform(-0.9, 0.9), ln=prng.choice((3, 4, 5, 6)),
                           c=prng.choice((2, 3, 3, 5))))
    for f in range(8):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(90 + f)
        if f == 0:
            throne(cv, 1.0, rng, crack=True)
        elif f == 1:
            throne(cv, 0.92, rng, crack=True)
            s = cv.new(); s.poly(star_pts(0, -52, 8, 32, 9, 0.1, random.Random(4), 0.35), 6)
            s.poly(star_pts(0, -52, 8, 16, 5, 0.1), 8); s.outline(1); cv.comp(s)
        else:
            t = f - 1.2
            stub = cv.new()
            if f < 6:
                for k, (x, w, h, ln, nt) in enumerate(THRONE[:5]):
                    stub.comp(blade(stub, x * 0.6, w, max(0, 16 - 3 * (f - 2)), ln * 0.5, random.Random(k)))
            cv.comp(crack_ground(cv, max(4, 26 - 3 * (f - 2)), random.Random(5), glow=f < 5))
            cv.comp(stub)
            S = cv.new()
            for d in sh:
                x = d['x'] + d['vx'] * t; y = d['y'] + d['vy'] * t + 1.0 * t * t
                if y > -1: y = -1
                if f >= 6 and d['c'] == 5: continue
                chip(S, x, y, d['a'] + d['va'] * t, d['ln'] - (2 if f >= 6 else 0), d['c'], core=6 if d['c'] == 5 else 4)
            S.outline(1, conn=4)
            cv.comp(S)
            if f >= 4:   # pó violeta subindo
                for k in range(5):
                    cv.px(rng.uniform(-30, 30), -rng.uniform(4, 40) - 4 * (f - 4), 6 if k % 2 else 7)
        frames.append(cv)
    return frames, P_OBS


def estilhaco_lancamento():
    frames = []
    W, H, gy = 84, 34, 26
    widths = [6, 14, 22, 30, 34, 36]
    for f, wd in enumerate(widths):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(40 + f)
        cv.comp(crack_ground(cv, wd, random.Random(12)))
        if f <= 2:   # clarão do punho no chão
            s = cv.new(); r = 10 - 2 * f
            s.poly(star_pts(0, -3, 5, r, max(1.5, r / 3), 0.3, random.Random(1), 0.3), 6)
            s.poly(star_pts(0, -3, 5, r / 2, 1, 0.3), 8); s.outline(1); cv.comp(s)
        S = cv.new()
        for k in range(2 + f):   # lascas de obsidiana saltando
            a = math.radians(rng.uniform(210, 330)); d = 4 + 2.2 * f + rng.uniform(0, 4)
            chip(S, d * math.cos(a) * 1.4, -2 + d * math.sin(a), a, 2 + (k % 2), 3, core=4)
        S.outline(1, conn=4); cv.comp(S)
        frames.append(cv)
    return frames, P_OBS


def ruina_vitoria():
    frames = []
    W, H, gy = 124, 190, 184
    nf = 10; rng = random.Random(3)
    motes = [dict(x=rng.uniform(-56, 56), y0=rng.uniform(0, 170), big=rng.random() < 0.4, ph=rng.uniform(0, 6.28),
                  a=rng.uniform(0, 3.14)) for _ in range(20)]
    for f in range(nf):
        cv = Cv(W, H, W // 2, gy)
        for m in motes:
            y = -((m['y0'] + f * 170 / nf) % 170) - 6          # sobe 170 px por volta do loop
            x = m['x'] + 3 * math.sin(m['ph'] + f * 0.628)
            L = cv.new()
            if m['big']:
                chip(L, x, y, m['a'] + f * 0.63, 3, 5, core=7)
            else:
                L.px(x, y, 7); L.px(x, y + 1, 6)
            L.outline(1, conn=4); cv.comp(L)
        frames.append(cv)
    return frames, P_OBS


def build():
    anims = [('estilhaco_lancamento', False, estilhaco_lancamento()), ('estilhaco_pilar', False, estilhaco_pilar()),
             ('estilhaco_fim', False, estilhaco_fim()), ('ruina_vitoria', True, ruina_vitoria())]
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
    pg = os.path.join(OUT, 'fx_solennar_0.png')
    Image.fromarray(page, 'RGBA').save(pg, optimize=True)
    data = {'fps': FPS, 'animacoes': {}}
    for name, loop, _ in anims:
        q = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        data['animacoes'][name] = {'loop': loop, 'quadros': [
            {'pagina': 0, 'rect': [int(it['pos'][0]), int(it['pos'][1]), int(it['img'].shape[1]), int(it['img'].shape[0])],
             'origem': [int(it['org'][0]), int(it['org'][1])]} for it in q]}
    data['notas'] = {
        'estilhaco_lancamento': 'origem no chão sob o punho do Solennar (quadro lancar)',
        'estilhaco_pilar': 'origem no chão no centro; 0-2 crescem (o 2 é o pico), 3-8 parado (~98 px de alto, ~46 px de largura)',
        'estilhaco_fim': 'origem no chão no centro; tocar depois de estilhaco_pilar',
        'ruina_vitoria': 'loop para a vitória: origem no chão sob o Solennar (~120x180 px)'}
    json.dump(data, open(os.path.join(OUT, 'fx_solennar.json'), 'w'), indent=1, ensure_ascii=False)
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
    shh = Image.new('RGBA', (Wd, Ht), (16, 13, 24, 255)); yy = 0
    for r in rows: shh.alpha_composite(r, (0, yy)); yy += r.height + 2
    shh.resize((Wd * SC, Ht * SC), Image.NEAREST).convert('RGB').save(os.path.join(PREV, 'folha_fx.png'))
    print('FX OK', page.shape, {n: len(data['animacoes'][n]['quadros']) for n in data['animacoes']})


if __name__ == '__main__':
    build()
