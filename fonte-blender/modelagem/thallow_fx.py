#!/usr/bin/env python3
"""FX do THALLOW (PASSO DA PENUMBRA) em pixel art, desenhados por código na mesma linguagem de scripts/fx_build.py
(paleta indexada, faixas de tom, contorno escuro de 1 px, alfa binário, 15 fps). Só importa a classe Cv dele.

Saída: /home/ruina/pdm/assets/thallow/pixel/fx_thallow.json + fx_thallow_0.png
Prévia: /home/ruina/work/out/thallow/folha_fx_thallow.png (4x) + fx_thallow.gif

penumbra_some   (8q)  origem no chão (centro da poça): a poça se abre e línguas de sombra sobem e se fecham
penumbra_surge  (8q)  origem no chão: a poça se abre e a sombra explode para cima e para fora, com brasas
penumbra_rastro (6q, loop) origem no chão: fiapos de fumaça-sombra subindo (pés no victory/intro, ou rastro)
Tudo virado para a DIREITA (o jogo espelha)."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fx_build import Cv, pal  # noqa: E402  (só leitura; nada é escrito pelo fx_build)

OUT_ASSET = '/home/ruina/pdm/assets/thallow/pixel'
OUT_PREV = '/home/ruina/work/out/thallow'
FPS = 15
P = pal('#040309', '#0b0c1f', '#1b1e3e', '#31366a', '#544d8c', '#8a7fc4', '#f2a22e', '#ffe9a2')
#        1 contorno  2 núcleo    3 sombra    4 azul      5 violeta   6 fumaça-cl 7 brasa     8 brasa-cl


def tongue(cv, x0, y0, h, lean, curl, w0, ph, tipcol=5, rng=None):
    """língua de sombra: traço curvo que afina, sobe de (x0,y0) h px; tons do pé (escuro) à ponta (violeta)."""
    n = max(6, int(h / 2.5))
    C = []
    for i in range(n + 1):
        t = i / n
        x = x0 + lean * h * t * t + curl * math.sin(ph + t * 4.6) * t ** 0.8
        y = y0 - h * t
        C.append((x, y))
    C = np.array(C)
    L, R = [], []
    for i in range(n + 1):
        t = i / n
        tg = C[min(i + 1, n)] - C[max(i - 1, 0)]; tg = tg / (np.linalg.norm(tg) + 1e-6)
        nm = np.array([-tg[1], tg[0]])
        w = w0 * (1 - t) ** 0.8 * (1 + 0.25 * math.sin(ph * 2 + t * 7)) * 0.5 + 0.35
        L.append(C[i] + nm * w); R.append(C[i] - nm * w)
    pts = [tuple(p) for p in L] + [tuple(p) for p in R[::-1]]
    T = cv.new(); T.poly(pts, 3)
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    tt = np.clip((y0 - (yy - cv.oy)) / max(h, 1), 0, 1)
    f = T.a > 0
    side = (xx - cv.ox) - (x0 + lean * h * tt * tt)
    T.a[f & (tt < 0.28)] = 2
    T.a[f & (tt >= 0.55)] = 4
    T.a[f & (tt >= 0.55) & (side < -0.4)] = 3            # sombra do lado esquerdo (luz vem da direita/cima)
    T.a[f & (tt >= 0.30) & (side > 0.9)] = 4                # borda iluminada à direita
    T.a[f & (tt >= 0.62) & (side > 0.9)] = 5
    T.a[f & (tt >= 0.80)] = tipcol
    return T


def puddle(cv, rx, ry, cy=0.0, rim=True, holes=0.0, seed=0):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    X = (xx - cv.ox); Y = (yy - cv.oy - cy)
    ang = np.arctan2(Y, X)
    wob = 1 + 0.10 * np.sin(ang * 5 + seed) + 0.06 * np.sin(ang * 11 + 2 * seed)
    e = np.sqrt((X / max(rx, 0.5)) ** 2 + (Y / max(ry, 0.5)) ** 2) / wob
    Lr = cv.new()
    f = e <= 1.0
    Lr.a[f] = 2
    if rim:
        Lr.a[f & (e > 0.72) & (Y < 0)] = 3                 # borda de trás iluminada
        Lr.a[f & (e > 0.86) & (Y < -ry * 0.3)] = 4
    if holes > 0:
        hm = f & (np.sin(X * 0.9 + seed) * np.cos(X * 0.37 - Y * 2.1 + seed) > 1 - 2 * holes) & (e > 0.55)
        Lr.a[hm] = 0
    return Lr


def fleck(cv, x, y, c=6, big=False):
    cv.px(x, y, c)
    if big:
        cv.px(x + 1, y, c); cv.px(x, y - 1, c)


def ember(cv, x, y, hot=True):
    cv.px(x, y, 8 if hot else 7)
    cv.px(x - 1, y, 7); cv.px(x + 1, y, 7); cv.px(x, y - 1, 7); cv.px(x, y + 1, 7)


# --------------------------------------------------------------------------------------------
def some():
    """fecha: poça abre, línguas sobem em volta e se dobram para o centro, colapsam numa coluna e somem na poça."""
    W, H, ox, oy = 180, 136, 90, 118
    rng = np.random.default_rng(7)
    # (x0 relativo ao raio, altura máx, inclinação para dentro, fase)
    TG = [(-1.00, 62, 0.42, 0.3), (-0.70, 80, 0.30, 1.7), (-0.35, 92, 0.12, 2.9), (0.05, 96, -0.04, 4.1),
          (0.40, 88, -0.16, 5.3), (0.72, 74, -0.30, 0.9), (1.00, 56, -0.44, 2.2)]
    seq = [  # raio x, raio y, fração de altura das línguas, quanto se dobram, extras
        (12, 2.5, 0.00, 0.0), (26, 5.0, 0.30, 0.0), (36, 7.0, 0.70, 0.2), (40, 8.0, 1.00, 0.55),
        (38, 7.5, 0.90, 1.00), (30, 6.0, 0.55, 1.35), (20, 4.0, 0.20, 1.5), (9, 2.0, 0.00, 0.0)]
    frames = []
    for f, (rx, ry, hf, bend) in enumerate(seq):
        cv = Cv(W, H, ox, oy)
        back = cv.new(); front = cv.new()
        for k, (u, hm, lean, ph) in enumerate(TG):
            if hf <= 0: break
            h = hm * hf * (0.85 + 0.15 * math.sin(k * 1.3 + f))
            x0 = u * rx * 0.85
            ln = lean * (0.6 + bend)                        # dobram para dentro (fechando)
            T = tongue(cv, x0, -ry * 0.2 * (1 if k % 2 else -1), h, ln, 7 + 4 * bend, 5 + 2.5 * (1 - abs(u)),
                       ph + f * 0.7, tipcol=5 if f < 5 else 4)
            (front if k % 2 else back).comp(T)
        if f == 5:   # colapso: coluna torcida no centro
            for s_ in (-1, 1):
                front.comp(tongue(cv, s_ * 4, 0, 46, -s_ * 0.18, 5, 7, 1.1 + s_, tipcol=5))
        back.outline(1, conn=8)
        cv.comp(back)
        pd = puddle(cv, rx, ry, seed=f + 3, holes=0.0 if f not in (0, 7) else 0.25)
        pd.outline(1, conn=4)
        cv.comp(pd)
        front.outline(1, conn=8)
        cv.comp(front)
        # fumaça solta / brasas que sobram
        if 2 <= f <= 6:
            for j in range(4 + f):
                a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0.5, 1.2) * rx
                fleck(cv, r * math.cos(a), -abs(r * math.sin(a)) * 1.6 - 6 - 6 * (f - 2), 6 if j % 3 else 5, j % 4 == 0)
        if f in (4, 5):
            ember(cv, 3, -64 + 10 * (f - 4), hot=f == 4); ember(cv, -4, -63 + 10 * (f - 4), hot=False)
        if f == 7:
            for j in range(6):
                fleck(cv, rng.uniform(-14, 14), rng.uniform(-14, -3), 5)
        frames.append(cv)
    return frames


def surge():
    """abre: poça aparece, a sombra jorra para cima e se abre para fora (como um manto rasgando), estilhaços e brasas."""
    W, H, ox, oy = 236, 148, 118, 130
    rng = np.random.default_rng(11)
    TG = [(-1.0, 58, -0.70, 0.4), (-0.65, 80, -0.45, 1.6), (-0.3, 96, -0.18, 2.8), (0.0, 104, 0.02, 3.9),
          (0.3, 94, 0.22, 5.1), (0.65, 78, 0.50, 0.7), (1.0, 56, 0.78, 2.0)]
    seq = [(10, 2.5, 0.0, 0.0), (30, 6.0, 0.55, 0.0), (40, 8.0, 1.00, 0.25), (46, 8.5, 0.95, 0.65),
           (48, 8.0, 0.70, 1.00), (42, 7.0, 0.42, 1.25), (30, 5.0, 0.18, 1.4), (14, 2.5, 0.0, 0.0)]
    frames = []
    for f, (rx, ry, hf, spread) in enumerate(seq):
        cv = Cv(W, H, ox, oy)
        back = cv.new(); front = cv.new()
        for k, (u, hm, lean, ph) in enumerate(TG):
            if hf <= 0: break
            h = hm * hf * (0.85 + 0.15 * math.cos(k * 1.7 + f))
            x0 = u * rx * 0.7
            ln = lean * (0.5 + spread)                     # abrem para fora
            gap = f >= 4 and (k + f) % 3 == 0                # rasgando: algumas somem
            if gap: continue
            T = tongue(cv, x0, -ry * 0.25 * (1 if k % 2 else -1), h, ln, 6 + 5 * spread, 6 + 2.5 * (1 - abs(u)),
                       ph - f * 0.6, tipcol=6 if f in (2, 3) else 5)
            (front if k % 2 == 0 else back).comp(T)
        back.outline(1, conn=8); cv.comp(back)
        pd = puddle(cv, rx, ry, seed=f + 9, holes=0.0 if f < 6 else 0.3)
        pd.outline(1, conn=4); cv.comp(pd)
        front.outline(1, conn=8); cv.comp(front)
        if f == 1:   # clarão de brasa saindo da poça
            for s_ in (-1, 1):
                ember(cv, s_ * 3, -6, hot=True)
        if 2 <= f <= 6:   # estilhaços de sombra voando para fora
            nfl = 10 - f
            for j in range(nfl):
                a = math.radians(rng.uniform(200, 340)); r = (18 + 14 * f) * rng.uniform(0.7, 1.1)
                x, y = r * math.cos(a), r * math.sin(a) * 0.9 - 8
                sh = cv.new(); dx, dy = math.cos(a), math.sin(a)
                sh.poly([(x - dx * 4, y - dy * 4), (x + dy * 1.4, y - dx * 1.4), (x + dx * 3, y + dy * 3),
                         (x - dy * 1.4, y + dx * 1.4)], 4 if j % 2 else 5)
                sh.outline(1, conn=4); cv.comp(sh)
            for j in range(3):
                a = math.radians(rng.uniform(220, 320)); r = (14 + 12 * f) * rng.uniform(0.6, 1.0)
                if f <= 4: ember(cv, r * math.cos(a), r * math.sin(a) - 10, hot=j == 0)
                else: fleck(cv, r * math.cos(a), r * math.sin(a) - 10, 7)
        if f == 7:
            for j in range(8):
                fleck(cv, rng.uniform(-22, 22), rng.uniform(-20, -3), 5 if j % 2 else 6)
        frames.append(cv)
    return frames


def rastro():
    """loop de 6: três fiapos que nascem no chão, sobem curvando e se desfazem, defasados."""
    W, H, ox, oy = 72, 72, 36, 64
    frames = []
    WS = [(-12, 0.0, 34, -0.25), (2, 1 / 3, 44, 0.12), (13, 2 / 3, 30, 0.35)]
    for f in range(6):
        cv = Cv(W, H, ox, oy)
        L = cv.new()
        for k, (x0, off, hm, lean) in enumerate(WS):
            ph = (f / 6 + off) % 1.0                       # idade do fiapo
            h = hm * (0.25 + 0.75 * ph)
            yb = -hm * 0.55 * max(0.0, ph - 0.45) / 0.55     # descola do chão no fim da vida
            w0 = 6.5 * (1 - 0.6 * ph)
            T = tongue(cv, x0 + 4 * lean * ph * 6, yb, h - (-yb) * 0.6, lean, 6, w0, k * 2.1 + ph * 6,
                       tipcol=6 if ph < 0.6 else 5)
            if ph > 0.7:   # desfazendo: fura a ponta
                yy, xx = np.mgrid[0:cv.h, 0:cv.w]
                T.a[(T.a > 0) & (np.sin(xx * 1.3 + yy * 0.7 + k) > 0.55)] = 0
            L.comp(T)
        pd = puddle(cv, 15, 2.6, seed=f, rim=True, holes=0.12)
        L.outline(1, conn=8)
        pd.outline(1, conn=4)
        cv.comp(L); cv.comp(pd)
        for j in range(3):
            a = (f * 1.05 + j * 2.1) % (2 * math.pi)
            fleck(cv, 16 * math.cos(a), -14 - ((f * 6 + j * 13) % 26), 6 if j else 5)
        frames.append(cv)
    return frames


# --------------------------------------------------------------------------------------------
def to_rgba(cv):
    p = np.array(P, np.uint8)
    return np.dstack([p[cv.a], (cv.a > 0).astype(np.uint8) * 255])


def build():
    anims = [('penumbra_some', False, some()), ('penumbra_surge', False, surge()), ('penumbra_rastro', True, rastro())]
    items = []
    for name, loop, frs in anims:
        for i, cv in enumerate(frs):
            img = to_rgba(cv)
            ys, xs = np.nonzero(img[:, :, 3])
            if len(xs) == 0: raise SystemExit(f'quadro vazio {name}[{i}]')
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            if x0 == 0 or y0 == 0 or x1 == cv.w or y1 == cv.h: print('AVISO encostou na borda', name, i)
            items.append(dict(name=name, i=i, img=img[y0:y1, x0:x1], org=(cv.ox - x0, cv.oy - y0)))
    PW = 512
    order = sorted(range(len(items)), key=lambda k: -items[k]['img'].shape[0])
    x = y = shelf = 0; pad = 1
    for k in order:
        h, w = items[k]['img'].shape[:2]
        if x + w + pad > PW: x = 0; y += shelf + pad; shelf = 0
        items[k]['pos'] = (x + pad, y + pad); x += w + pad; shelf = max(shelf, h)
    PH = 1 << (y + shelf + 2 * pad - 1).bit_length()
    page = np.zeros((PH, PW, 4), np.uint8)
    for it in items:
        (px_, py_), (h, w) = it['pos'], it['img'].shape[:2]
        page[py_:py_ + h, px_:px_ + w] = it['img']
    os.makedirs(OUT_ASSET, exist_ok=True); os.makedirs(OUT_PREV, exist_ok=True)
    for f in os.listdir(OUT_ASSET):
        if f.startswith('fx_thallow_') and f.endswith('.png'): os.remove(os.path.join(OUT_ASSET, f))
    Image.fromarray(page, 'RGBA').save(os.path.join(OUT_ASSET, 'fx_thallow_0.png'), optimize=True)
    data = {'fps': FPS, 'pagina_png': ['fx_thallow_0.png'], 'animacoes': {}}
    for name, loop, frs in anims:
        q = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        data['animacoes'][name] = {'loop': loop, 'quadros': [
            {'pagina': 0, 'rect': [int(t['pos'][0]), int(t['pos'][1]), int(t['img'].shape[1]), int(t['img'].shape[0])],
             'origem': [int(t['org'][0]), int(t['org'][1])]} for t in q]}
    data['notas'] = {
        'penumbra_some': 'origem no chão, no centro da poça (pés do Thallow); tocar no quadro do especial anterior ao '
                         '"lancar" para fechar sobre o corpo que derrete',
        'penumbra_surge': 'origem no chão onde ele reaparece; tocar no quadro "reaparece"',
        'penumbra_rastro': 'loop; origem no chão; fiapos aos pés no victory/intro ou como rastro do teleporte',
    }
    json.dump(data, open(os.path.join(OUT_ASSET, 'fx_thallow.json'), 'w'), indent=1, ensure_ascii=False)
    preview(anims, items)
    print('FX_THALLOW OK', {n: len(f) for n, _, f in anims}, page.shape)


def preview(anims, items):
    SC = 4; rows = []
    for name, loop, frs in anims:
        its = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        L = max(it['org'][0] for it in its); R = max(it['img'].shape[1] - it['org'][0] for it in its)
        T = max(it['org'][1] for it in its); B = max(it['img'].shape[0] - it['org'][1] for it in its)
        cw, ch = L + R + 4, T + B + 4
        row = Image.new('RGBA', ((cw + 2) * len(its) + 2, ch + 12), (24, 20, 34, 255)); d = ImageDraw.Draw(row)
        d.text((2, 0), f'{name} ({len(its)}q{" loop" if loop else ""})', fill=(200, 200, 220, 255))
        for k, it in enumerate(its):
            ox = 2 + k * (cw + 2); oy = 10
            d.rectangle([ox, oy, ox + cw - 1, oy + ch - 1], fill=(78, 70, 96, 255))
            gx, gy = ox + 2 + L, oy + 2 + T
            d.line([ox, gy, ox + cw - 1, gy], fill=(100, 92, 120, 255))
            row.alpha_composite(Image.fromarray(it['img'], 'RGBA'), (gx - it['org'][0], gy - it['org'][1]))
        rows.append(row)
    Wd = max(r.width for r in rows); Ht = sum(r.height + 2 for r in rows)
    sheet = Image.new('RGBA', (Wd, Ht), (16, 13, 24, 255)); y = 0
    for r in rows: sheet.alpha_composite(r, (0, y)); y += r.height + 2
    sheet.resize((Wd * SC, Ht * SC), Image.NEAREST).save(os.path.join(OUT_PREV, 'folha_fx_thallow.png'))


if __name__ == '__main__':
    build()
