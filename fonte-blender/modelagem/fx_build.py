#!/usr/bin/env python3
"""Efeitos (FX) em pixel art para "Ruína Arcana" — desenhados à mão por código.

Saída: /home/ruina/pdm/assets/fx/fx.json + fx_N.png (formato do CONTRATO_PIXEL)
Prévia: /home/ruina/work/out/fx/folha_fx.png (4x) + fx_anim.gif
"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw

OUT_ASSET = '/home/ruina/pdm/assets/fx'
OUT_PREV = '/home/ruina/work/out/fx'
FPS = 15

# --------------------------------------------------------------------------------------------
# Paletas (índice 0 = transparente). Cores casadas com as paletas dos personagens.
def pal(*hexes):
    return [(0, 0, 0)] + [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in hexes]

P_HIT = pal('#2c0805', '#c8321a', '#ff7a1c', '#ffc83a', '#fff3a0', '#ffffff')
#            1 contorno  2 vermelho  3 laranja  4 âmbar    5 amarelo  6 branco
P_BLK = pal('#08183a', '#2f5fc8', '#6cb8ff', '#c4ecff', '#ffffff')
#            1 contorno  2 azul      3 azul-cl  4 gelo     5 branco
P_DUST = pal('#3a2618', '#7a5a3e', '#a8865e', '#d3be9d', '#5a3c26', '#efe2c4')
#             1 contorno  2 sombra    3 meio     4 luz      5 pedrinha 6 brilho
P_VIO = pal('#160334', '#3c3072', '#654b9e', '#9b61ea', '#d493ff', '#f8caff', '#ffffff')
#            1 contorno  2 vio-esc   3 vio-med  4 violeta  5 lilás    6 rosado   7 branco
P_ROOT = pal('#120307', '#3b1c1a', '#6b412b', '#9d734d', '#4ba435', '#76d738', '#c0f362', '#f3fcbe',
             '#522c20', '#001e00')
#             1 contorno  2 casca-esc 3 casca     4 casca-cl  5 seiva-esc 6 seiva   7 seiva-cl 8 seiva-br
#             9 terra    10 contorno seiva
P_KO = pal('#2c0805', '#bb7826', '#f3da83', '#fdf7d0', '#ffffff', '#d493ff')


# --------------------------------------------------------------------------------------------
class Cv:
    """Canvas indexado; coordenadas relativas à origem (ox, oy)."""

    def __init__(s, w, h, ox, oy):
        s.w, s.h, s.ox, s.oy = w, h, ox, oy
        s.a = np.zeros((h, w), np.uint8)

    def new(s):
        return Cv(s.w, s.h, s.ox, s.oy)

    def _mask(s, fn):
        im = Image.new('L', (s.w, s.h), 0)
        fn(ImageDraw.Draw(im))
        return np.asarray(im) > 0

    def T(s, pts):
        return [(round(x + s.ox), round(y + s.oy)) for x, y in pts]

    def poly(s, pts, c):
        m = s._mask(lambda d: d.polygon(s.T(pts), fill=255, outline=255))
        s.a[m] = c

    def line(s, p0, p1, c, w=1):
        m = s._mask(lambda d: d.line(s.T([p0, p1]), fill=255, width=w))
        s.a[m] = c

    def px(s, x, y, c):
        X, Y = round(x + s.ox), round(y + s.oy)
        if 0 <= X < s.w and 0 <= Y < s.h:
            s.a[Y, X] = c

    def rect(s, x, y, w, h, c):
        for yy in range(h):
            for xx in range(w):
                s.px(x + xx, y + yy, c)

    def disc(s, x, y, r, c):
        X, Y = x + s.ox, y + s.oy
        yy, xx = np.mgrid[0:s.h, 0:s.w]
        s.a[(xx - X) ** 2 + (yy - Y) ** 2 <= r * r + 0.3] = c

    def ring(s, cx, cy, rx, ry, c, th=1, a0=0, a1=360, step=None, gaps=None):
        """anel elíptico com espessura; gaps = função(ângulo_graus)->bool para furar."""
        n = int(max(rx, ry) * 8) + 16
        for i in range(n + 1):
            ang = a0 + (a1 - a0) * i / n
            if gaps and gaps(ang % 360):
                continue
            t = math.radians(ang)
            for k in range(th):
                s.px(cx + (rx - k) * math.cos(t), cy + (ry - k) * math.sin(t), c)

    def outline(s, c, conn=8, only=None):
        f = s.a > 0
        d = f.copy()
        sh = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if conn == 8:
            sh += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        fp = np.pad(f, 1)
        for dy, dx in sh:
            d |= fp[1 + dy:1 + dy + s.h, 1 + dx:1 + dx + s.w]
        o = d & ~f
        if only is not None:
            o &= only
        s.a[o] = c

    def comp(s, o):
        m = o.a > 0
        s.a[m] = o.a[m]

    def recolor(s, src, dst):
        s.a[s.a == src] = dst


def star_pts(cx, cy, n, ro, ri, rot, rng=None, jit=0.0, sx=1.0, dirx=0.0):
    pts = []
    for i in range(2 * n):
        a = rot + math.pi * i / n
        r = ro if i % 2 == 0 else ri
        if rng is not None and jit:
            r *= 1 + rng.uniform(-jit, jit)
        # alonga as pontas que apontam para a direita (direção do golpe)
        r *= 1 + dirx * max(0.0, math.cos(a)) ** 3
        pts.append((cx + r * math.cos(a) * sx, cy + r * math.sin(a)))
    return pts


def shard(cv, x, y, ang, ln, c, w=1):
    dx, dy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
    cv.line((x - dx, y - dy), (x + dx, y + dy), c, w)


# Runas originais (5x5) — traços angulosos próprios do jogo
GLYPHS = [
    ["###..", "#.#..", "#.###", "#...#", "###.#"],
    ["..#..", ".#.#.", "#.#.#", "..#..", ".###."],
    ["#.#.#", ".###.", "..#..", ".#.#.", "#...#"],
    ["##.##", "#...#", ".#.#.", "..#..", ".###."],
    ["#..##", "##..#", ".#.#.", "#..##", "##..."],
    [".###.", "#...#", "#.#.#", "..#..", "#.#.#"],
]


def glyph(cv, gi, x, y, c, flip=False):
    g = GLYPHS[gi % len(GLYPHS)]
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch == '#':
                cv.px(x + (4 - i if flip else i) - 2, y + j - 2, c)


# --------------------------------------------------------------------------------------------
# FAÍSCAS DE ACERTO
def faisca(size):
    """size: 'fraca' (~24 px) ou 'forte' (~40 px)."""
    forte = size == 'forte'
    S = 0.9 if not forte else 1.45
    W = 36 if not forte else 64
    frames = []
    rng = random.Random(7 if not forte else 11)
    n = 5 if not forte else 7
    rot0 = -0.18
    spec = [  # (tipo, raio externo, raio interno)
        ('pre', 5, 1.6), ('burst', 11, 3.6), ('max', 12.5, 3.2), ('raios', 12.5, 6), ('cacos', 13, 0)]
    if forte:
        spec = [('pre', 4.5, 1.4), ('burst', 10.5, 3.3), ('max', 12.5, 3.0), ('max2', 12.8, 4.5),
                ('raios', 13, 7), ('cacos', 13.5, 0)]
    for k, (kind, ro, ri) in enumerate(spec):
        cv = Cv(W, W, W // 2, W // 2)
        ro *= S
        ri *= S
        r2 = random.Random(100 + k + (50 if forte else 0))
        if kind == 'pre':
            cv.poly(star_pts(0, 0, 4, ro, ri, math.pi / 4 + rot0, sx=1.0), 5)
            cv.poly(star_pts(0, 0, 4, ro * 0.55, ri * 0.6, math.pi / 4 + rot0), 6)
            cv.outline(1)
        elif kind in ('burst', 'max', 'max2'):
            jit = 0.22
            rr = random.Random(5 + (9 if forte else 0))
            outer = star_pts(0, 0, n, ro, ri, rot0, rr, jit, dirx=0.35)
            if forte:
                # segunda estrela vermelha atrás, girada
                back = star_pts(0, 0, n, ro * 0.92, ri * 1.1, rot0 + math.pi / n, random.Random(3), 0.25, dirx=0.2)
                cv.poly(back, 2)
            cv.poly(outer, 3)
            cv.poly([(x * 0.68, y * 0.68) for x, y in outer], 4)
            cv.poly([(x * 0.42, y * 0.42) for x, y in outer], 5)
            cv.poly([(x * 0.2, y * 0.2) for x, y in outer], 6)
            if kind in ('max', 'max2'):
                # o miolo estoura: abre um buraco anguloso no centro
                hole = star_pts(0, 0, n, ri * (1.1 if kind == 'max' else 1.8), ri * (0.7 if kind == 'max' else 1.2),
                                rot0 + math.pi / n)
                tmp = cv.new()
                tmp.poly(hole, 1)
                cv.a[tmp.a > 0] = 0
                # borda interna branca do buraco
                f = cv.a > 0
                edge = np.zeros_like(f)
                for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    edge |= np.roll(np.roll(tmp.a > 0, dy, 0), dx, 1)
                cv.a[edge & f] = 6
            cv.outline(1)
            if forte and kind != 'burst':
                # estilhaços voando à frente (direita)
                for i in range(5):
                    a = r2.uniform(-1.0, 1.0)
                    rad = ro * r2.uniform(1.0, 1.25)
                    shard(cv, rad * math.cos(a), rad * math.sin(a), a, 4, 5, 1)
        elif kind == 'raios':
            for i in range(n):
                a = rot0 + 2 * math.pi * i / n + r2.uniform(-0.12, 0.12)
                r_in, r_out = ri, ro * (1.0 + 0.3 * max(0, math.cos(a)) ** 3)
                ca, sa = math.cos(a), math.sin(a)
                wv = 1.4 * S
                cv.poly([(r_in * ca, r_in * sa), ((r_in + r_out) / 2 * ca - wv * sa, (r_in + r_out) / 2 * sa + wv * ca),
                         (r_out * ca, r_out * sa), ((r_in + r_out) / 2 * ca + wv * sa, (r_in + r_out) / 2 * sa - wv * ca)],
                        4)
                cv.px((r_in + r_out) / 2 * ca, (r_in + r_out) / 2 * sa, 6)
            cv.outline(1)
            if forte:
                cv2 = cv.new()
                cv2.ring(0, 0, 8 * S * 0.6, 8 * S * 0.6, 5, 1, gaps=lambda g: (g % 60) < 22)
                cv.comp(cv2)
        elif kind == 'cacos':
            for i in range(n):
                a = rot0 + 2 * math.pi * i / n + 0.2
                rad = ro * (1.0 + 0.25 * max(0, math.cos(a)) ** 3)
                x, y = rad * math.cos(a), rad * math.sin(a)
                cv.rect(x, y, 2 if forte else 1, 2 if forte else 1, 3 if i % 2 else 4)
            if forte:
                cv.outline(1, conn=4)
        frames.append(cv)
    return frames, P_HIT


def faisca_defesa():
    """Faísca de defesa: escudo hexagonal azul-gelo que se forma e estilhaça."""
    frames = []
    W = 48

    def hexa(r, sq=1.0):
        return [(r * 0.62 * math.cos(math.radians(a)) * sq, r * math.sin(math.radians(a))) for a in range(-90, 270, 60)]

    def facets(cv, r, c_out, c_in, c_core, hole=0):
        cv.poly(hexa(r), c_out)
        cv.poly(hexa(r * 0.7), c_in)
        if hole:
            tmp = cv.new()
            tmp.poly(hexa(r * hole), 1)
            cv.a[tmp.a > 0] = 0
        else:
            cv.poly(hexa(r * 0.35), c_core)

    specs = ['pre', 'forma', 'max', 'racha', 'estilhaca', 'cacos']
    for k, kind in enumerate(specs):
        cv = Cv(W, W, W // 2, W // 2)
        rng = random.Random(40 + k)
        if kind == 'pre':
            cv.poly(star_pts(0, 0, 4, 6, 1.5, 0, sx=0.8), 4)
            cv.px(0, 0, 5)
            cv.outline(1)
        elif kind == 'forma':
            facets(cv, 11, 3, 4, 5)
            # linhas de faceta
            for a in range(-90, 270, 60):
                t = math.radians(a)
                cv.line((0, 0), (11 * 0.62 * math.cos(t), 11 * math.sin(t)), 5)
            cv.outline(1)
        elif kind == 'max':
            facets(cv, 17, 3, 4, 5, hole=0.45)
            for a in range(-90, 270, 60):
                t = math.radians(a)
                cv.line((8 * 0.62 * math.cos(t), 8 * math.sin(t)), (17 * 0.62 * math.cos(t), 17 * math.sin(t)), 5)
            cv.outline(1)
            # brilho em cruz no meio
            cv.poly(star_pts(0, 0, 4, 3.2, 1.2, 0, sx=0.8), 5)
            # quatro centelhas laterais
            for sgn in (-1, 1):
                cv.line((sgn * 13, -10), (sgn * 17, -14), 4)
                cv.line((sgn * 13, 10), (sgn * 17, 14), 4)
        elif kind == 'racha':
            # anel hexagonal com rachaduras (segmentos se afastando)
            for i, a in enumerate(range(-90, 270, 60)):
                t0, t1 = math.radians(a), math.radians(a + 60)
                mid = math.radians(a + 30)
                off = 2.0
                ox, oy = off * 0.62 * math.cos(mid), off * math.sin(mid)
                r_o, r_i = 19, 13
                p = [(r_o * 0.62 * math.cos(t0) + ox, r_o * math.sin(t0) + oy),
                     (r_o * 0.62 * math.cos(t1) + ox, r_o * math.sin(t1) + oy),
                     (r_i * 0.62 * math.cos(t1) + ox, r_i * math.sin(t1) + oy),
                     (r_i * 0.62 * math.cos(t0) + ox, r_i * math.sin(t0) + oy)]
                seg = cv.new()
                seg.poly(p, 3)
                seg.poly([(x * 0.98, y * 0.98) for x, y in p[:2]] + [((p[1][0] + p[2][0]) / 2, (p[1][1] + p[2][1]) / 2),
                                                                     ((p[0][0] + p[3][0]) / 2,
                                                                      (p[0][1] + p[3][1]) / 2)], 4)
                seg.outline(1)
                cv.comp(seg)
            cv.px(0, 0, 5)
            cv.px(-1, 0, 4); cv.px(1, 0, 4); cv.px(0, -1, 4); cv.px(0, 1, 4)
        elif kind == 'estilhaca':
            for i, a in enumerate(range(-90, 270, 30)):
                mid = math.radians(a + 15)
                r = 20 + rng.uniform(0, 3)
                x, y = r * 0.7 * math.cos(mid), r * math.sin(mid)
                seg = cv.new()
                ang = mid + math.pi / 2 + rng.uniform(-0.4, 0.4)
                shard(seg, x, y, ang, 5, 4 if i % 2 else 3, 2)
                seg.px(x, y, 5)
                seg.outline(1)
                cv.comp(seg)
        elif kind == 'cacos':
            for i, a in enumerate(range(-90, 270, 30)):
                mid = math.radians(a + 15 + 6)
                r = 23 + rng.uniform(0, 2)
                x, y = r * 0.72 * math.cos(mid), r * math.sin(mid)
                cv.px(x, y, 4 if i % 2 else 3)
                if i % 3 == 0:
                    cv.px(x + 1, y, 3)
        frames.append(cv)
    return frames, P_BLK


# --------------------------------------------------------------------------------------------
# POEIRA
def blob(cv, x, y, r, rng, cols=(4, 3, 2), squash=0.75, holes=0.0):
    """nuvenzinha angulosa com 3 tons (luz em cima-esquerda) — desenhada numa camada própria."""
    n = 9
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.15, 0.15)
        rr = r * rng.uniform(0.82, 1.12)
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a) * squash))
    L = cv.new()
    L.poly(pts, cols[1])
    # tons por faixas inclinadas
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    X, Y = xx - cv.ox - x, yy - cv.oy - y
    f = L.a > 0
    v = (Y / (r * squash + 0.01)) + 0.35 * (X / (r + 0.01))
    L.a[f & (v < -0.35)] = cols[0]
    L.a[f & (v > 0.45)] = cols[2]
    if holes > 0:
        hm = f & (np.sin(X * 1.7 + Y * 2.3 + x) * np.cos(X * 1.1 - Y * 1.9 + y) > 1 - 2 * holes)
        L.a[hm] = 0
    return L


def puff(cv, x, y, r, rng, cols, squash=0.85):
    """tufo de poeira: blob principal + calombos em cima (formato de couve-flor anguloso)."""
    L = cv.new()
    parts = [(x, y, r)]
    for k in range(3 if r >= 3 else 0):
        a = math.radians(-150 + k * 60 + rng.uniform(-15, 15))
        parts.append((x + r * 0.7 * math.cos(a), y + r * 0.6 * math.sin(a) * squash, r * rng.uniform(0.5, 0.65)))
    for (bx, by, br) in parts:
        L.comp(blob(cv, bx, by, br, rng, cols, squash))
    return L


def poeira(kind):
    frames = []
    if kind == 'pouso':
        W, H, gy = 64, 28, 24
        R = [2.5, 4, 5, 5.5, 4.5, 3]
        DX = [4, 8, 12, 15, 17, 19]
        LIFT = [0, 1, 2, 3.5, 5, 6.5]
        groups = [(1, 0, 1.0), (1, 6, 0.7), (-1, 0, 1.0), (-1, 6, 0.7)]
    else:
        W, H, gy = 100, 48, 42
        R = [3.5, 6, 8, 9, 8.5, 7, 5.5, 3.5]
        DX = [5, 10, 15, 19, 22, 25, 27, 29]
        LIFT = [0, 1.5, 3, 5, 7, 9, 11, 13]
        groups = [(1, 0, 1.0), (1, 9, 0.75), (1, 17, 0.55), (-1, 0, 1.0), (-1, 9, 0.75), (-1, 17, 0.55), (0, 0, 0.9)]
    nf = len(R)
    prng = random.Random(21)
    pebbles = [(prng.uniform(-14, 14), prng.uniform(-3.2, 3.2), prng.uniform(-6.5, -3.5), prng.choice((1, 2)))
               for _ in range(9)]
    for f in range(nf):
        cv = Cv(W, H, W // 2, gy)
        rng = random.Random(8)
        late = f >= nf - 2
        layers = []
        for (side, off, sc) in groups:
            r = R[f] * sc
            if side == 0:
                if not (1 <= f <= nf - 3):
                    continue
                x, y = 0, -r * 0.7 - LIFT[f] * 1.4 - 3
            else:
                x = side * (DX[f] * (0.6 + 0.4 * sc) + off * (0.6 + f * 0.1))
                y = -r * 0.75 - LIFT[f] * (1.2 - sc * 0.5)
            if f == 0:
                cols = (6, 6, 4)
            elif f < nf // 2:
                cols = (6, 4, 3)
            elif not late:
                cols = (4, 3, 2)
            else:
                cols = (4, 4, 3)
            if late:
                # dissipa: se parte em tufinhos que sobem
                for k in range(3):
                    a = math.radians(-160 + k * 70)
                    layers.append(blob(cv, x + r * 0.9 * math.cos(a), y + r * 0.6 * math.sin(a) - (f - nf + 3),
                                       max(1.0, r * (0.45 if f == nf - 2 else 0.3)), rng, cols, 0.85))
            else:
                layers.append(puff(cv, x, y, r, rng, cols))
        for L in layers:
            if f < nf - 1:
                L.outline(1 if f < nf - 2 else 2, conn=4)
            L.a[cv.oy + 1:, :] = 0
            cv.comp(L)
        if kind == 'queda' and f <= 5:
            for (px0, vx, vy, sz) in pebbles:
                tt = f + 0.7
                x = px0 + vx * tt * 1.6
                y = vy * tt * 1.3 + 1.0 * tt * tt
                if y <= -1:
                    cv.rect(x, y - sz, sz, sz, 5)
        frames.append(cv)
    return frames, P_DUST


# --------------------------------------------------------------------------------------------
# LANÇA RÚNICA (Ysolde)
def lanca_runica():
    frames = []
    W, H = 76, 32
    nf = 6
    prng = random.Random(77)
    parts = [(prng.uniform(0, 1), prng.uniform(-5, 5), prng.choice((1, 1, 2))) for _ in range(9)]
    for f in range(nf):
        cv = Cv(W, H, 40, H // 2)
        ph = 2 * math.pi * f / nf
        back = cv.new()
        # partículas do rastro (atrás)
        for i, (o, yy, sz) in enumerate(parts):
            u = (o + f / nf) % 1.0            # 0 = perto da cauda, 1 = longe
            x = -27 - u * 12
            y = yy * (0.4 + u) * 0.8
            c = 6 if u < 0.3 else (5 if u < 0.6 else 4)
            back.rect(x, y, sz, sz if u < 0.7 else 1, c)
        back.outline(1, conn=4)
        cv.comp(back)

        # runas atrás da haste (hélice)
        def runes(front):
            L = cv.new()
            for k in range(3):
                th = ph + k * 2 * math.pi / 3
                depth = math.cos(th)
                if (depth >= 0) != front:
                    continue
                x = -4 - k * 9
                y = round(7.5 * math.sin(th))
                c = 7 if depth > 0.75 else (6 if depth >= 0 else 3)
                glyph(L, k * 2 + (f // 3), x, y, c)
            if front:
                L.outline(1, conn=8)
            else:
                L.outline(2, conn=4)
            return L

        cv.comp(runes(False))
        body = cv.new()
        # aura ondulada da haste
        for x in range(-28, 14):
            u = (x + 28) / 42.0           # 0 na cauda, 1 na ponta
            th = 1 + 3.2 * u ** 0.7 + 0.8 * math.sin(x * 0.55 - ph * 2) * (0.4 + u)
            th = max(0.6, th)
            for y in range(-int(th + 1), int(th + 1) + 1):
                if abs(y) <= th:
                    body.px(x, y, 4)
        # núcleo claro da haste
        for x in range(-24, 15):
            u = (x + 24) / 39.0
            th = 0.4 + 1.6 * u
            for y in range(-int(th), int(th) + 1):
                body.px(x, y, 6 if abs(y) >= th - 0.5 and th > 1 else 7)
        # pedaços soltos da cauda (pulsam)
        for i, x in enumerate((-32, -36)):
            if (f + i) % 2 == 0:
                body.rect(x, 0, 3 - i, 1, 5)
        # ponta: losango farpado anguloso
        pulse = 1 if f % 3 == 0 else 0
        head = [(32 + pulse, 0), (23, -7 - pulse), (20, -3), (13, -2), (13, 2), (20, 3), (23, 7 + pulse)]
        body.poly(head, 4)
        body.poly([(29 + pulse, 0), (22, -4), (16, -1), (16, 1), (22, 4)], 5)
        body.poly([(27, 0), (21, -2), (17, 0), (21, 2)], 7)
        body.line((14, 0), (30 + pulse, 0), 7)
        # guarda (aletas) atrás da ponta
        body.poly([(13, -2), (10, -6), (8, -5), (10, -1)], 5)
        body.poly([(13, 2), (10, 6), (8, 5), (10, 1)], 5)
        body.outline(1, conn=8)
        # contorno escuro interno ao redor do núcleo vira violeta médio (pixel de transição)
        cv.comp(body)
        cv.comp(runes(True))
        # centelhas no pulso
        if f % 3 == 0:
            for (x, y) in ((24, -10), (19, 9)):
                cv.px(x, y, 7)
                cv.px(x - 1, y, 5); cv.px(x + 1, y, 5); cv.px(x, y - 1, 5); cv.px(x, y + 1, 5)
        frames.append(cv)
    return frames, P_VIO


def lanca_impacto():
    frames = []
    W = 72
    spec = ['flash', 'burst', 'anel1', 'anel2', 'anel3', 'resto', 'fim']
    rng0 = random.Random(5)
    gl = [(rng0.uniform(0, 2 * math.pi), rng0.randrange(6)) for _ in range(6)]
    for k, kind in enumerate(spec):
        cv = Cv(W, W, W // 2, W // 2)
        rng = random.Random(60 + k)
        if kind == 'flash':
            cv.poly([(8, 0), (0, -11), (-5, 0), (0, 11)], 5)
            cv.poly([(5, 0), (0, -7), (-3, 0), (0, 7)], 7)
            cv.outline(1)
        elif kind == 'burst':
            s = star_pts(0, 0, 8, 15, 5, 0.1, random.Random(2), 0.25, dirx=0.3)
            cv.poly(s, 4)
            cv.poly([(x * 0.65, y * 0.65) for x, y in s], 5)
            cv.poly([(x * 0.38, y * 0.38) for x, y in s], 7)
            cv.outline(1)
            o = cv.new()
            o.ring(0, 0, 9, 9, 7, 1, gaps=lambda g: (g % 45) < 10)
            cv.comp(o)
        elif kind.startswith('anel'):
            i = int(kind[-1])
            R = [0, 14, 20, 25][i]
            th = [0, 3, 2, 2][i]
            L = cv.new()
            octo = lambda g: False if i == 1 else ((g + 10 * i) % 45) < (6 + 6 * i)
            for kk in range(th):
                L.ring(0, 0, R - kk, R - kk, 5 if kk == th - 1 else 4, 1, gaps=octo)
            # borda interna branca
            L.ring(0, 0, R - th, R - th, 7 if i < 3 else 6, 1, gaps=lambda g: (g % 45) < (12 + 8 * i))
            L.outline(1, conn=4)
            cv.comp(L)
            # centro ainda queimando
            if i == 1:
                c = cv.new()
                c.poly(star_pts(0, 0, 4, 8, 2, 0.4), 6)
                c.poly(star_pts(0, 0, 4, 4, 1, 0.4), 7)
                c.outline(1)
                cv.comp(c)
            elif i == 2:
                cv.px(0, 0, 6)
            # runas estilhaçadas voando
            G = cv.new()
            for j, (a, gi) in enumerate(gl):
                r = [0, 9, 15, 20][i] + j % 2 * 2
                col = 7 if i == 1 else (6 if i == 2 else 5)
                glyph(G, gi, r * math.cos(a), r * math.sin(a), col, flip=(j + i) % 2 == 0)
            G.outline(2 if i == 3 else 1, conn=4)
            cv.comp(G)
            # cacos
            for j in range(8):
                a = rng.uniform(0, 2 * math.pi)
                r = R + rng.uniform(1, 5)
                shard(cv, r * math.cos(a), r * math.sin(a), a, 2 + (i < 3), 6)
        elif kind == 'resto':
            G = cv.new()
            for j, (a, gi) in enumerate(gl[::2]):
                r = 24
                glyph(G, gi, r * math.cos(a), r * math.sin(a), 4)
            G.outline(2, conn=4)
            cv.comp(G)
            cv.ring(0, 0, 28, 28, 3, 1, gaps=lambda g: (g % 45) > 9)
            for j in range(8):
                a = rng.uniform(0, 2 * math.pi)
                cv.px(27 * math.cos(a), 27 * math.sin(a), 5)
        elif kind == 'fim':
            for j, (a, gi) in enumerate(gl[::3]):
                r = 26
                x, y = r * math.cos(a), r * math.sin(a)
                cv.px(x, y, 3); cv.px(x + 1, y - 1, 3); cv.px(x - 1, y + 1, 2)
            for j in range(6):
                a = rng.uniform(0, 2 * math.pi)
                cv.px(30 * math.cos(a), 30 * math.sin(a), 4)
        frames.append(cv)
    return frames, P_VIO


def runa_lancamento():
    """círculo de runa traçado na mão da Ysolde (visto em leve perspectiva: elipse em pé)."""
    frames = []
    W = 52
    RX, RY = 12, 18           # anel externo
    rx, ry = 8, 12.5          # anel interno
    spec = ['ponto', 'traca1', 'traca2', 'traca3', 'cheio', 'clarao', 'gira', 'quebra', 'some']
    for k, kind in enumerate(spec):
        cv = Cv(W, W, W // 2, W // 2)
        rot = k * 22
        if kind == 'ponto':
            cv.poly(star_pts(0, 0, 4, 5, 1.2, 0, sx=0.8), 6)
            cv.px(0, 0, 7)
            cv.outline(1)
            frames.append(cv); continue
        if kind == 'some':
            for a in range(0, 360, 40):
                t = math.radians(a + rot)
                cv.px((RX + 4) * math.cos(t), (RY + 5) * math.sin(t), 4)
            for a in range(20, 360, 90):
                t = math.radians(a + rot)
                cv.px((RX + 2) * math.cos(t), (RY + 3) * math.sin(t), 3)
            frames.append(cv); continue
        L = cv.new()
        grow = {'traca1': 0.33, 'traca2': 0.66, 'traca3': 1.0}.get(kind, 1.0)
        exp = {'gira': 1.0, 'quebra': 2.5}.get(kind, 0.0)
        hot = kind == 'clarao'
        c_ring = 7 if hot else (5 if kind != 'quebra' else 4)
        c_in = 6 if hot else 4
        gaps = (lambda g: (g % 60) < 22) if kind == 'quebra' else None
        a0 = -90
        # anel interno é traçado primeiro, externo depois
        gi = grow * 1.5
        L.ring(0, 0, rx + exp, ry + exp, c_in, 1, a0 + rot, a0 + rot + 360 * min(1, gi), gaps=gaps)
        if gi > 1:
            L.ring(0, 0, RX + exp, RY + exp, c_ring, 2, a0 - rot, a0 - rot + 360 * min(1, (gi - 1) * 2), gaps=gaps)
        if grow >= 1:
            # triângulo inscrito girando (traço anguloso)
            if kind != 'quebra':
                tri = [((rx - 1 + exp) * math.cos(math.radians(a + rot * 2)), (ry - 1 + exp) * math.sin(math.radians(a + rot * 2)))
                       for a in (-90, 30, 150)]
                for i in range(3):
                    L.line(tri[i], tri[(i + 1) % 3], c_in if not hot else 6)
            # pequenas marcas (dentes) no anel externo
            for a in range(0, 360, 30):
                t = math.radians(a - rot)
                if gaps and gaps(a % 360):
                    continue
                L.px((RX + 2 + exp) * math.cos(t), (RY + 2 + exp) * math.sin(t), c_ring)
        L.outline(1, conn=8)
        cv.comp(L)
        # runas na faixa entre anéis (sobre o anel, com contorno próprio)
        if grow >= 0.66:
            G = cv.new()
            nG = 2 if grow < 1 else 4
            for j in range(nG):
                t = math.radians(-90 + j * 90 + rot * (1 if kind != 'quebra' else 1.4))
                r_e = (RX + rx) / 2 + exp * 1.3
                r_f = (RY + ry) / 2 + exp * 1.3
                glyph(G, j + 1, r_e * math.cos(t) * 1.25, r_f * math.sin(t) * 1.05,
                      7 if hot else (6 if kind != 'quebra' else 5))
            G.outline(1, conn=4)
            cv.comp(G)
        # miolo
        if kind in ('cheio', 'clarao', 'gira'):
            core = cv.new()
            r = {'cheio': 3, 'clarao': 6, 'gira': 2}[kind]
            core.poly(star_pts(0, 0, 4, r + 1, max(1, r * 0.35), math.radians(rot), sx=0.8), 6 if not hot else 7)
            core.outline(1 if not hot else 5)
            cv.comp(core)
            if hot:
                for sgn in (-1, 1):
                    cv.line((0, sgn * (RY + 4)), (0, sgn * (RY + 8)), 7)
                    cv.line((sgn * (RX + 4), 0), (sgn * (RX + 8), 0), 6)
        frames.append(cv)
    return frames, P_VIO


# --------------------------------------------------------------------------------------------
# RAÍZES DO BOSQUE (Morrowen)
class Root:
    """raiz retorcida e pontuda que rompe o chão inclinada para a frente."""

    def __init__(s, seed, H, wb, lean):
        r = random.Random(seed)
        s.H, s.wb, s.lean = H, wb, lean
        s.curve = r.uniform(4, 8) * (1 if lean >= 0 else -1)
        s.amp = r.uniform(1.2, 2.2)
        s.fr = r.uniform(0.16, 0.22)
        s.ph = r.uniform(0, 6.28)
        s.sp = r.uniform(0, 1)
        s.thorns = []
        h = r.uniform(6, 9)
        side = r.choice((-1, 1))
        while h < H - 5:
            s.thorns.append((h, side, r.uniform(3.0, 5.0) * (1 - 0.4 * h / H)))
            side = -side
            h += r.uniform(4, 7)
        # gavinha que se enrola para fora
        s.branch = (r.uniform(0.3, 0.5) * H, r.choice((-1, 1)), r.uniform(6, 9))

    def c(s, h):
        u = h / s.H
        return s.lean * h + s.curve * u * u + s.amp * math.sin(h * s.fr + s.ph) * min(1, h / 8)

    def w(s, h):
        u = h / s.H
        return s.wb * (1 - u) ** 1.1 + 0.35 + 2.0 * max(0.0, 1 - h / 4)

    def draw(s, cv, x0, vis, glow=0, sap_boost=0.0):
        L = cv.new()
        sink = (1 - vis) * s.H
        for hr in np.arange(sink, s.H + 0.01, 0.5):
            ys = -(hr - sink)
            cx = x0 + s.c(hr)
            ww = s.w(hr)
            for xi in range(int(math.floor(cx - ww)), int(math.ceil(cx + ww)) + 1):
                u = (xi - cx) / max(ww, 0.6)
                if abs(u) > 1.05:
                    continue
                v = (hr * 0.2 + u * 0.6 + s.sp) % 1.0          # sulcos em espiral
                band = int(hr * 0.2 + u * 0.6 + s.sp)
                if v < 0.16:
                    col = 6 if (band % 2 == 0 or sap_boost > 0.5) else 2
                elif v < 0.24 and band % 2 == 0:
                    col = 7 if u > -0.2 else 5               # brilho da seiva na borda do sulco
                elif u < -0.4:
                    col = 2
                elif u > 0.5:
                    col = 4
                else:
                    col = 3
                L.px(xi, ys, col)
            if ww < 0.8:
                L.px(round(cx), ys, 3 if hr < s.H - 3 else 6)
        # gavinha lateral
        hb, sd, ln = s.branch
        if hb > sink + 2:
            bx, by = x0 + s.c(hb), -(hb - sink)
            pts = []
            for i in range(9):
                t = i / 8
                ang = math.radians(-20 - 110 * t)            # vai para fora e enrola para cima
                pts.append((bx + sd * (s.w(hb) * 0.5 + ln * 0.8 * math.sin(t * 2.2)),
                            by - ln * (0.5 * t + 0.6 * t * t)))
            for i in range(8):
                L.line(pts[i], pts[i + 1], 3 if i < 4 else 4, 2 if i < 2 else 1)
            L.px(pts[-1][0], pts[-1][1], 7)
        # espinhos (triângulos agudos com ponta clara)
        for (ht, sd, ln) in s.thorns:
            if ht < sink + 1:
                continue
            cx, ys, ww = x0 + s.c(ht), -(ht - sink), s.w(ht)
            ex = cx + sd * (ww - 0.4)
            tipx, tipy = ex + sd * ln, ys - ln * 0.9
            L.poly([(ex, ys + 1.5), (ex, ys - 1.2), (tipx, tipy)], 2)
            L.px(tipx, tipy, 5 if glow else 4)
            L.px(ex + sd * ln * 0.6, ys - ln * 0.55, 4)
        # ponta: espinho final brilhando de seiva
        if s.H > sink + 1:
            tx, ty = x0 + s.c(s.H), -(s.H - sink)
            L.px(tx, ty, 8); L.px(tx, ty + 1, 7); L.px(tx, ty + 2, 6)
        if glow:
            m = (L.a == 6)
            L.a[(L.a == 5)] = 6
            L.a[m] = 7
            if glow == 2:
                yy, xx = np.mgrid[0:cv.h, 0:cv.w]
                L.a[m & ((xx + yy) % 3 == 0)] = 8
        L.outline(1, conn=8)
        L.a[cv.oy + 1:, :] = 0
        return L


def mound(cv, x, size, rng, fly=0.0):
    """montinho de terra quebrada + torrões (fly: torrões voando)."""
    L = cv.new()
    w = size
    L.poly([(x - w, 0), (x - w * 0.5, -2), (x, -3), (x + w * 0.6, -2), (x + w, 0), (x + w, 1), (x - w, 1)], 9)
    for i in range(int(w)):
        xx = x - w + 1 + i * 2 * w / max(1, w)
        if rng.random() < 0.5:
            L.px(xx, -1, 3)
    # rachadura de seiva no chão
    L.px(x - 1, 0, 6); L.px(x + 1, 0, 6); L.px(x, 0, 7)
    if fly > 0:
        for j in range(4):
            a = math.radians(rng.uniform(200, 340))
            d = fly * rng.uniform(4, 9)
            gx, gy = x + d * math.cos(a), -2 + d * math.sin(a) + fly * fly * 1.5
            if gy < 0:
                L.rect(gx, gy, 2, 1 + j % 2, 9 if j % 2 else 3)
    L.outline(1, conn=4)
    L.a[cv.oy + 2:, :] = 0
    return L


ROOT_SHAPES = [  # (seed, altura, largura base, inclinação)
    (11, 46, 4.0, 0.16), (23, 36, 3.4, 0.05), (37, 54, 4.4, 0.22), (41, 32, 3.2, -0.08)]
VIS_CURVE = [0.38, 0.78, 1.06, 1.0, 0.97, 0.80, 0.50, 0.18]   # vida de cada raiz (8 quadros)
ROOT_BIRTH_X = 22
ROOT_DRIFT = 6      # px por quadro que cada raiz anda para trás dentro do sprite (= velocidade ideal / 15)


def raizes():
    frames = []
    W, H, gy = 76, 64, 60
    nf = 8
    roots = [Root(*s) for s in ROOT_SHAPES]
    for f in range(nf):
        cv = Cv(W, H, 36, gy)
        # cada raiz j nasce no quadro 2j (mod 8); vive 8 quadros
        alive = []
        for j in range(4):
            age = (f - 2 * j) % nf
            alive.append((age, j))
        alive.sort(key=lambda t: -t[0])        # mais velha (atrás/esquerda) primeiro
        for age, j in alive:
            x = ROOT_BIRTH_X - age * ROOT_DRIFT
            vis = VIS_CURVE[age]
            rng = random.Random(1000 + j * 10 + age)
            if age <= 2:
                cv.comp(mound(cv, x, 6, rng, fly=[1.0, 1.8, 0.0][age]))
            elif age >= 6:
                cv.comp(mound(cv, x, 5, rng))
            Lr = roots[j].draw(cv, x, vis)
            cv.comp(Lr)
        frames.append(cv)
    return frames, P_ROOT


def raizes_fim():
    frames = []
    W, H, gy = 88, 72, 66
    roots = [Root(*s) for s in ROOT_SHAPES]
    pos = [(16, 0, 0.95), (4, 2, 1.0), (-8, 1, 0.85)]   # x, forma, vis
    prng = random.Random(9)
    shards_ = []
    for (x, j, vis) in pos:
        Hh = roots[j].H * vis
        for i in range(7):
            h = prng.uniform(4, Hh)
            shards_.append(dict(x=x + roots[j].c(h), y=-h, vx=prng.uniform(-2.6, 2.6) + 0.6, vy=prng.uniform(-4.5, -1.5),
                                a=prng.uniform(0, 3.14), va=prng.uniform(-0.8, 0.8), ln=prng.choice((3, 4, 5)),
                                kind='lasca'))
        for i in range(4):
            h = prng.uniform(4, Hh)
            shards_.append(dict(x=x + roots[j].c(h), y=-h, vx=prng.uniform(-3, 3), vy=prng.uniform(-5, -2), a=0, va=0,
                                ln=2, kind='seiva'))
    nf = 8
    for f in range(nf):
        cv = Cv(W, H, 42, gy)
        if f <= 1:
            for (x, j, vis) in pos:
                cv.comp(mound(cv, x, 5, random.Random(j)))
                cv.comp(roots[j].draw(cv, x, vis + 0.05 * f, glow=1 + f, sap_boost=1.0))
            if f == 1:
                for (x, j, vis) in pos:
                    hh = roots[j].H * vis * 0.5
                    cx = x + roots[j].c(hh)
                    cv.px(cx - 6, -hh, 8); cv.px(cx + 6, -hh - 3, 8)
        else:
            t = f - 1.5
            # tocos que afundam
            for (x, j, vis) in pos:
                sv = max(0.0, 0.32 - 0.07 * (f - 2))
                if sv > 0.04:
                    stub = roots[j].draw(cv, x, sv * 0.5)
                    # corta o toco: só os ~10px de baixo, com topo lascado
                    cut = cv.oy - int(10 - (f - 2) * 2)
                    stub.a[:max(0, cut), :] = 0
                    cv.comp(stub)
                cv.comp(mound(cv, x, 5, random.Random(j)))
            # estalo central no primeiro quadro da explosão
            if f == 2:
                for (x, j, vis) in pos:
                    hh = roots[j].H * vis * 0.45
                    s = cv.new()
                    s.poly(star_pts(x + roots[j].c(hh), -hh, 5, 7, 2.5, 0.3, random.Random(j), 0.3), 7)
                    s.poly(star_pts(x + roots[j].c(hh), -hh, 5, 3.5, 1.2, 0.3), 8)
                    s.outline(10)
                    cv.comp(s)
            S = cv.new()
            for sd in shards_:
                x = sd['x'] + sd['vx'] * t
                y = sd['y'] + sd['vy'] * t + 1.1 * t * t
                if y > -1:
                    y = -1
                    if f >= 6 and sd['kind'] == 'seiva':
                        continue
                if sd['kind'] == 'lasca':
                    shard(S, x, y, sd['a'] + sd['va'] * t, sd['ln'] - (1 if f >= 6 else 0), 3 if f < 5 else 2, 1)
                    S.px(x, y, 4)
                else:
                    S.rect(x, y, 2, 2, 7 if f < 4 else 6)
                    S.px(x, y, 8 if f < 4 else 7)
            if f < nf - 1:
                S.outline(1, conn=4)
            cv.comp(S)
        frames.append(cv)
    return frames, P_ROOT


# --------------------------------------------------------------------------------------------
def aura_ko():
    frames = []
    W = 112
    spec = ['flash', 'estrela', 'anel', 'anel2', 'raios', 'resto', 'fim']
    for k, kind in enumerate(spec):
        cv = Cv(W, W, W // 2, W // 2)
        rng = random.Random(300 + k)
        if kind == 'flash':
            s = star_pts(0, 0, 6, 22, 6, 0.0, random.Random(1), 0.2)
            cv.poly(s, 4); cv.poly([(x * .6, y * .6) for x, y in s], 5)
            cv.outline(1)
        elif kind == 'estrela':
            s = star_pts(0, 0, 10, 40, 12, 0.15, random.Random(2), 0.25)
            cv.poly(s, 3); cv.poly([(x * .7, y * .7) for x, y in s], 4); cv.poly([(x * .45, y * .45) for x, y in s], 5)
            cv.outline(1)
            o = cv.new(); o.ring(0, 0, 22, 22, 6, 1, gaps=lambda g: (g % 36) < 10); cv.comp(o)
        elif kind in ('anel', 'anel2'):
            R = 32 if kind == 'anel' else 42
            th = 4 if kind == 'anel' else 2
            L = cv.new()
            for kk in range(th):
                L.ring(0, 0, R - kk, R - kk, 4 if kk < th - 1 else 5, 1,
                       gaps=None if kind == 'anel' else (lambda g: (g % 30) < 8))
            L.outline(1, conn=4)
            cv.comp(L)
            for i in range(12):
                a = 2 * math.pi * i / 12 + 0.1 + k * 0.1
                r0, r1 = R * 0.35, R * (0.9 if kind == 'anel' else 1.25)
                cv.line((r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a)), 5 if i % 2 else 6)
            if kind == 'anel':
                c = cv.new(); c.poly(star_pts(0, 0, 4, 10, 3, 0.4), 5); c.outline(4); cv.comp(c)
        elif kind == 'raios':
            for i in range(12):
                a = 2 * math.pi * i / 12 + 0.3
                shard(cv, 46 * math.cos(a), 46 * math.sin(a), a, 8, 3 if i % 2 else 6, 2 if i % 3 == 0 else 1)
            cv.ring(0, 0, 48, 48, 3, 1, gaps=lambda g: (g % 30) < 16)
        elif kind == 'resto':
            for i in range(12):
                a = 2 * math.pi * i / 12 + 0.35
                cv.rect(50 * math.cos(a), 50 * math.sin(a), 2, 2, 3 if i % 2 else 6)
        elif kind == 'fim':
            for i in range(0, 12, 2):
                a = 2 * math.pi * i / 12 + 0.4
                cv.px(52 * math.cos(a), 52 * math.sin(a), 2)
        frames.append(cv)
    return frames, P_KO


# --------------------------------------------------------------------------------------------
def to_rgba(cv, palette):
    p = np.array(palette, np.uint8)
    rgb = p[cv.a]
    a = (cv.a > 0).astype(np.uint8) * 255
    return np.dstack([rgb, a])


def build():
    anims = [
        ('faisca_fraca', False, faisca('fraca')),
        ('faisca_forte', False, faisca('forte')),
        ('faisca_defesa', False, faisca_defesa()),
        ('poeira_pouso', False, poeira('pouso')),
        ('poeira_queda', False, poeira('queda')),
        ('lanca_runica', True, lanca_runica()),
        ('lanca_runica_impacto', False, lanca_impacto()),
        ('runa_lancamento', False, runa_lancamento()),
        ('raizes', True, raizes()),
        ('raizes_fim', False, raizes_fim()),
        ('aura_ko', False, aura_ko()),
    ]
    # recorte (trim) de cada quadro
    items = []
    for name, loop, (frs, palette) in anims:
        for i, cv in enumerate(frs):
            img = to_rgba(cv, palette)
            ys, xs = np.nonzero(img[:, :, 3])
            if len(xs) == 0:
                raise SystemExit(f'quadro vazio: {name}[{i}]')
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            items.append(dict(name=name, i=i, img=img[y0:y1, x0:x1], org=(cv.ox - x0, cv.oy - y0), full=img, cv=cv))
    # empacotamento em prateleiras (1 página de até 1024 de largura)
    PW = 512
    order = sorted(range(len(items)), key=lambda k: -items[k]['img'].shape[0])
    x = y = shelf = 0
    pad = 1
    for k in order:
        h, w = items[k]['img'].shape[:2]
        if x + w + pad > PW:
            x = 0; y += shelf + pad; shelf = 0
        items[k]['pos'] = (x + pad, y + pad)
        x += w + pad
        shelf = max(shelf, h)
    PH = y + shelf + 2 * pad
    PH = 1 << (PH - 1).bit_length()
    page = np.zeros((PH, PW, 4), np.uint8)
    for it in items:
        (px_, py_), (h, w) = it['pos'], it['img'].shape[:2]
        page[py_:py_ + h, px_:px_ + w] = it['img']
    os.makedirs(OUT_ASSET, exist_ok=True)
    os.makedirs(OUT_PREV, exist_ok=True)
    for f in os.listdir(OUT_ASSET):
        if f.startswith('fx_') and f.endswith('.png'):
            os.remove(os.path.join(OUT_ASSET, f))
    Image.fromarray(page, 'RGBA').save(os.path.join(OUT_ASSET, 'fx_0.png'), optimize=True)
    data = {'fps': FPS, 'pagina_png': ['fx_0.png'], 'animacoes': {}}
    for name, loop, (frs, palette) in anims:
        q = []
        for it in items:
            if it['name'] != name:
                continue
            h, w = it['img'].shape[:2]
            q.append(dict(i=it['i'], d={'pagina': 0, 'rect': [int(it['pos'][0]), int(it['pos'][1]), int(w), int(h)],
                                        'origem': [int(it['org'][0]), int(it['org'][1])]}))
        q.sort(key=lambda t: t['i'])
        data['animacoes'][name] = {'loop': loop, 'quadros': [t['d'] for t in q]}
    data['notas'] = {
        'raizes_velocidade_ideal_px_s': ROOT_DRIFT * FPS,
        'raizes': 'origem no chão; cada raiz recua %d px/quadro dentro do sprite, então movendo o nó a %d px/s '
                  'as raízes ficam paradas no mundo (sobem à frente, afundam atrás)' % (ROOT_DRIFT, ROOT_DRIFT * FPS),
        'lanca_runica': 'origem no centro da lança; ponta em +32 px; aponta para a direita',
        'runa_lancamento': 'origem no centro do círculo; quadro 5 é o clarão do disparo',
    }
    with open(os.path.join(OUT_ASSET, 'fx.json'), 'w') as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    preview(anims, items, data)


def preview(anims, items, data):
    SC = 4
    rows = []
    for name, loop, (frs, palette) in anims:
        its = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        # célula comum alinhada pela origem
        L = max(it['org'][0] for it in its); R = max(it['img'].shape[1] - it['org'][0] for it in its)
        T = max(it['org'][1] for it in its); B = max(it['img'].shape[0] - it['org'][1] for it in its)
        cw, ch = L + R + 4, T + B + 4
        row = Image.new('RGBA', ((cw + 2) * len(its) + 2, ch + 12), (24, 20, 34, 255))
        d = ImageDraw.Draw(row)
        d.text((2, 0), f'{name} ({len(its)}q{" loop" if loop else ""})', fill=(200, 200, 220, 255))
        for k, it in enumerate(its):
            ox = 2 + k * (cw + 2)
            oy = 10
            d.rectangle([ox, oy, ox + cw - 1, oy + ch - 1], fill=(40, 34, 56, 255))
            # linha do chão / cruz da origem
            gx, gy = ox + 2 + L, oy + 2 + T
            d.line([ox, gy, ox + cw - 1, gy], fill=(64, 56, 84, 255))
            d.line([gx, oy, gx, oy + ch - 1], fill=(64, 56, 84, 255))
            im = Image.fromarray(it['img'], 'RGBA')
            row.alpha_composite(im, (gx - it['org'][0], gy - it['org'][1]))
        rows.append(row)
    Wd = max(r.width for r in rows)
    Ht = sum(r.height + 2 for r in rows)
    sheet = Image.new('RGBA', (Wd, Ht), (16, 13, 24, 255))
    y = 0
    for r in rows:
        sheet.alpha_composite(r, (0, y)); y += r.height + 2
    sheet = sheet.resize((Wd * SC, Ht * SC), Image.NEAREST)
    sheet.save(os.path.join(OUT_PREV, 'folha_fx.png'))
    # recortes por grupo para inspeção
    # gif animado: todas as animações lado a lado, cada uma em loop no seu ritmo
    cells = []
    for name, loop, (frs, palette) in anims:
        its = sorted([it for it in items if it['name'] == name], key=lambda t: t['i'])
        cells.append((name, its))
    CW, CH = 120, 100
    cols = 4
    nr = (len(cells) + cols - 1) // cols
    gif = []
    for t in range(48):
        fr = Image.new('RGBA', (CW * cols, CH * nr), (30, 24, 44, 255))
        d = ImageDraw.Draw(fr)
        for n, (name, its) in enumerate(cells):
            cx, cy = (n % cols) * CW, (n // cols) * CH
            d.text((cx + 2, cy + 1), name, fill=(150, 150, 170, 255))
            k = t % (len(its) + (0 if data['animacoes'][name]['loop'] else 3))
            gx, gy = cx + CW // 2, cy + 64
            if name.startswith(('raizes', 'poeira')):
                gy = cy + 92
                d.line([cx, gy, cx + CW - 1, gy], fill=(80, 64, 60, 255))
            if k < len(its):
                it = its[k]
                im = Image.fromarray(it['img'], 'RGBA')
                ox = 0
                if name == 'raizes':
                    ox = -40 + (t * ROOT_DRIFT) % 80   # movimento simulado do projétil
                fr.alpha_composite(im, (gx + ox - it['org'][0], gy - it['org'][1]))
        gif.append(fr.resize((fr.width * 2, fr.height * 2), Image.NEAREST).convert('RGB'))
    gif[0].save(os.path.join(OUT_PREV, 'fx_anim.gif'), save_all=True, append_images=gif[1:],
                duration=int(1000 / FPS), loop=0)


if __name__ == '__main__':
    build()
