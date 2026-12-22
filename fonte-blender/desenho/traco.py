"""Prancheta para desenhar retratos à mão em pixel art: formas curvas preenchidas por tom e traço de nanquim com peso variável.
O desenho é feito 8x maior e reduzido: cada pixel fica com o material que mais ocupa a área dele; a borda do traço vira
um tom intermediário do próprio material (nunca uma cor fora da paleta)."""
import numpy as np, math
from PIL import Image, ImageDraw
F = 2          # subpixels por unidade de desenho
U = 4          # unidades de desenho por pixel final

def curva(pts, fecha=False, n=14):
    """Catmull-Rom pelos pontos; ponto com 3º valor = canto vivo"""
    P = [(p[0], p[1]) for p in pts]; C = [len(p) > 2 for p in pts]; N = len(P); o = []
    for i in range(N if fecha else N - 1):
        a, b = P[i], P[(i + 1) % N]
        p = P[i - 1] if (i > 0 or fecha) and not C[i] else a
        q = P[(i + 2) % N] if (i + 2 < N or fecha) and not C[(i + 1) % N] else b
        for k in range(n):
            t = k / n; t2 = t * t; t3 = t2 * t
            o.append(tuple(.5 * (2 * a[j] + (b[j] - p[j]) * t + (2 * p[j] - 5 * a[j] + 4 * b[j] - q[j]) * t2 + (3 * a[j] - p[j] - 3 * b[j] + q[j]) * t3) for j in (0, 1)))
    if not fecha: o.append(P[-1])
    return o

class Prancheta:
    def __init__(s, w, h, rampas, tinta):
        s.w, s.h = w, h; s.W, s.H = w * U * F, h * U * F; s.r = rampas; s.nomes = list(rampas); s.tinta = tinta
        s.mat = np.full((s.H, s.W), -1, np.int16); s.tom = np.zeros((s.H, s.W), np.float32); s.lin = np.zeros((s.H, s.W), np.uint8); s.pon = np.zeros((s.H, s.W), bool); s.M = np.eye(3)
    def grupo(s, ang=0, cx=0, cy=0, esc=1, dx=0, dy=0):
        a = math.radians(ang); c, k = math.cos(a) * esc, math.sin(a) * esc
        s.M = np.array([[c, -k, cx - c * cx + k * cy + dx], [k, c, cy - k * cx - c * cy + dy], [0, 0, 1]])
    def _t(s, pts): return [((s.M[0, 0] * x + s.M[0, 1] * y + s.M[0, 2]) * F, (s.M[1, 0] * x + s.M[1, 1] * y + s.M[1, 2]) * F) for x, y in pts]
    def mascara(s, pts, reto=False):
        im = Image.new('L', (s.W, s.H)); ImageDraw.Draw(im).polygon(s._t([p[:2] for p in pts] if reto else curva(pts, True)), fill=1); return np.asarray(im).astype(bool)
    def forma(s, mat, tom, pts, em=None, reto=False, linhas=True):
        """preenche; `em` recorta dentro de outra máscara. Forma nova por cima apaga o traço que estava embaixo."""
        m = s.mascara(pts, reto)
        if em is not None: m &= em
        s.mat[m] = s.nomes.index(mat); s.tom[m] = tom
        if linhas and em is None: s.lin[m] = 0; s.pon[m] = False
        return m
    def luz(s, tom, pts, em, reto=False):
        """muda só o tom, dentro da máscara"""
        m = s.mascara(pts, reto) & em; s.tom[m] = tom; return m
    def traco(s, pts, g=(1, 4, 1), em=None, cor=1, reto=False):
        """traço com peso: g = grossuras ao longo da linha"""
        c = s._t([p[:2] for p in pts] if reto else curva(pts)); e = math.hypot(s.M[0, 0], s.M[1, 0]); im = Image.new('L', (s.W, s.H)); d = ImageDraw.Draw(im); n = len(c)
        xs = np.linspace(0, 1, len(g))
        for i in range(n - 1):
            L = max(1, int(math.dist(c[i], c[i + 1]) / 1.5))
            for k in range(L + 1):
                t = k / L; x = c[i][0] + (c[i + 1][0] - c[i][0]) * t; y = c[i][1] + (c[i + 1][1] - c[i][1]) * t
                r = np.interp((i + t) / (n - 1), xs, g) * F * e / 2; d.ellipse((x - r, y - r, x + r, y + r), fill=1)
        m = np.asarray(im).astype(bool)
        if em is not None: m &= em
        s.lin[m] = cor
    def pesponto(s, pts, passo=16, cheio=9, g=3, cor=4):
        """costura: traço interrompido"""
        c = curva(pts); a = 0; seg = []
        for i in range(len(c) - 1):
            d = math.dist(c[i], c[i + 1]); n = max(1, int(d)); 
            for k in range(n):
                q = (c[i][0] + (c[i + 1][0] - c[i][0]) * k / n, c[i][1] + (c[i + 1][1] - c[i][1]) * k / n)
                if (a % passo) < cheio: seg.append(q)
                elif seg: s.traco([seg[0], seg[-1]], (g, g), cor=cor); seg = []
                a += d / n
    def pontilha(s, pts, em):
        """pontinhos um tom abaixo (barba por fazer, tecido)"""
        s.pon |= s.mascara(pts) & em
    def fio(s, m, reg, d=5, g=3, cor=3):
        """fio de luz por dentro da borda direita da máscara, só na região dada"""
        d = int(d * F); r = int(g * F); e = m & s.mascara(reg)
        x = m.copy()
        for _ in range(r): y = x.copy(); y[1:] &= x[:-1]; y[:-1] &= x[1:]; y[:, 1:] &= x[:, :-1]; y[:, :-1] &= x[:, 1:]; x = y
        v = np.zeros_like(x); v[d // 3:, :-d] = x[:-(d // 3) or None, d:]
        s.lin[x & ~v & e] = cor
    def contorno(s, m, g=4, cor=1):
        """traço em volta de uma máscara, metade para fora"""
        r = int(g * F / 2); f = m.copy(); d = m.copy()
        for _ in range(r):
            for a in (f,): 
                x = a.copy(); x[1:] |= a[:-1]; x[:-1] |= a[1:]; x[:, 1:] |= a[:, :-1]; x[:, :-1] |= a[:, 1:]; f = x
            x = d.copy(); x[1:] &= d[:-1]; x[:-1] &= d[1:]; x[:, 1:] &= d[:, :-1]; x[:, :-1] &= d[:, 1:]; d = x
        s.lin[f & ~d] = cor
    def reduz(s):
        k = U * F; B = lambda a: a.reshape(s.h, k, s.w, k).transpose(0, 2, 1, 3).reshape(s.h, s.w, k * k)
        m, t, l = B(s.mat), B(s.tom), B(s.lin); pon = B(s.pon).mean(2) > .5; n = len(s.nomes)
        cont = np.stack([(m == i).sum(2) for i in range(-1, n)], 2); venc = cont.argmax(2) - 1
        out = np.zeros((s.h, s.w, 4), np.uint8); tin = [None] + [np.array(c) for c in s.tinta]
        cob = np.stack([(l == i).mean(2) for i in range(1, len(tin))], 2); tot = cob.sum(2)
        for y in range(s.h):
            for x in range(s.w):
                v = venc[y, x]
                if tot[y, x] > .46: out[y, x] = (*tin[cob[y, x].argmax() + 1], 255); continue
                if v < 0: continue
                rp = s.r[s.nomes[v]]; q = m[y, x] == v; i = float(t[y, x][q].mean())
                if tot[y, x] > .2: i -= 1.0 if tot[y, x] < .33 else 1.8
                elif pon[y, x] and (x + 2 * (y % 2 * 1)) % 4 == 0: i -= .8
                out[y, x] = (*rp[int(np.clip(round(i), 0, len(rp) - 1))], 255)
        return Image.fromarray(out)
    def salva_fim(s, arq, x0=12, y0=2, papel=(246, 234, 210)):
        """tela final: corta a barra na mesma inclinação da faixa (y = 178 - x/20) e põe o contorno de papel de 2 px.
        A imagem já sai na posição da tela: o jogo desenha em (0, 0)."""
        a = np.asarray(s.reduz()); T = np.zeros((184, s.w + x0 + 4, 4), np.uint8); h = min(s.h, 184 - y0); T[y0:y0 + h, x0:x0 + s.w] = a[:h]
        m = T[..., 3] > 0; b = np.zeros_like(m); H, W = m.shape
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if dx * dx + dy * dy <= 5: b[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] |= m[max(0, -dy):H + min(0, -dy), max(0, -dx):W + min(0, -dx)]
        T[b & ~m] = (*papel, 255); yy, xx = np.mgrid[:H, :W]; T[yy >= np.floor(178 - xx / 20)] = 0
        Image.fromarray(T).save(arq)
