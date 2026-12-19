"""Gera a gravação do círculo de runas da arena (imagem plana vista de cima, usada pelo material do chão no
Blender) e a textura de dados do brilho já projetada na perspectiva do palco 2D (usada pelo shader do chão).
Saídas (em OUTDIR):
  runas_mandala.png  4096x4096 L, 255 = sulco gravado (vista de cima, cobre +-MANDALA_EXT m em volta do centro)
  runas_brilho.png   RGB na projeção do palco: R = sulco, G = halo (sulco borrado), B = ângulo em volta do centro (0..1)
  runas_brilho.json  retângulo do mundo 2D coberto por runas_brilho.png
"""
import sys, math, random, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, "/home/ruina/work/scripts")
from sant2d_const import *

OUTDIR = sys.argv[1] if len(sys.argv) > 1 else "/home/ruina/work/out/sant2d"
N = 4096; SS = 2                       # desenha em 2x e reduz (antisserrilhado)
NS = N * SS
PPM = NS / (2 * MANDALA_EXT)           # px por metro no desenho
img = Image.new("L", (NS, NS), 0)
dr = ImageDraw.Draw(img)
cx = cy = NS / 2
def P(r, a):   # polar (m, rad; a=0 -> +X, sentido anti-horário visto de cima, +Y para longe = para cima na imagem)
    return (cx + r * math.cos(a) * PPM, cy - r * math.sin(a) * PPM)
def circ(r, w):
    rr = r * PPM; dr.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=255, width=max(1, int(w * PPM)))
def linha(p, q, w):
    w = int(w * PPM); dr.line((p, q), fill=255, width=w)
    for c in (p, q): dr.ellipse((c[0] - w / 2, c[1] - w / 2, c[0] + w / 2, c[1] + w / 2), fill=255)

# ---------------- glifos ----------------
rnd = random.Random(11)
def glifo(seed, W=120, H=170, lw=13):
    """Runa original: haste + ramos angulosos + às vezes arco ou ponto, numa grade 3x4."""
    r = random.Random(seed)
    g = Image.new("L", (W, H), 0); d = ImageDraw.Draw(g)
    mx, my = 18, 16
    def n(c, l): return (mx + c * (W - 2 * mx) / 2, my + l * (H - 2 * my) / 3)
    def ln(a, b):
        d.line((a, b), fill=255, width=lw)
        for c in (a, b): d.ellipse((c[0] - lw / 2, c[1] - lw / 2, c[0] + lw / 2, c[1] + lw / 2), fill=255)
    tipo = r.random()
    col = 1 if tipo < 0.7 else r.choice((0, 2))
    ln(n(col, 0), n(col, 3))
    if tipo > 0.85: ln(n(2 - col, 0), n(2 - col, 3))
    nramos = r.randint(1, 3)
    for _ in range(nramos):
        l0 = r.choice((0, 1, 2)); lado = r.choice((-1, 1))
        c1 = max(0, min(2, col + lado * r.choice((1, 2))))
        l1 = max(0, min(3, l0 + r.choice((-1, 1, 1))))
        if c1 == col: c1 = max(0, min(2, col + lado))
        ln(n(col, l0), n(c1, l1))
        if r.random() < 0.3: ln(n(c1, l1), n(c1, min(3, l1 + 1)))
    if r.random() < 0.35:
        c = n(r.choice((0, 2)), r.choice((1, 2))); rr = 12
        d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), outline=255, width=lw - 3)
    if r.random() < 0.3:
        c = n(col, 0); a = 22
        d.arc((c[0] - a, c[1] - a * 0.6, c[0] + a, c[1] + a * 1.4), 200, 340, fill=255, width=lw - 2)
    return g
GLIFOS = [glifo(100 + k) for k in range(18)]

def faixa_glifos(r_in, r_out, n, a0=0.0, seed=0, escala=1.0):
    r = random.Random(seed)
    h = (r_out - r_in) * PPM * escala
    for k in range(n):
        a = a0 + 2 * math.pi * k / n
        g = r.choice(GLIFOS)
        w = int(h * g.width / g.height)
        gg = g.resize((w, int(h)), Image.LANCZOS)
        # topo do glifo para fora: gira de (90° - a)
        rot = gg.rotate(math.degrees(a) - 90, resample=Image.BICUBIC, expand=True)
        c = P((r_in + r_out) / 2, a)
        img.paste(255, (int(c[0] - rot.width / 2), int(c[1] - rot.height / 2)), rot)

# ---------------- desenho ----------------
# anel externo: bordas duplas e faixa principal de runas
circ(3.47, 0.022); circ(3.41, 0.012)
faixa_glifos(3.04, 3.35, 44, 0.02, seed=1)
for k in range(8):   # losangos separadores nos 8 rumos
    a = 2 * math.pi * k / 8 + math.pi / 44
    c = P(3.195, a); s = 0.06 * PPM
    pts = [P(3.195 + 0.07, a), P(3.195, a + 0.022), P(3.195 - 0.07, a), P(3.195, a - 0.022)]
    dr.polygon(pts, fill=255)
circ(2.98, 0.02)
# faixa intermediária: raios + glifos menores + arcos
for k in range(16):
    a = 2 * math.pi * k / 16
    linha(P(2.12, a), P(2.45, a), 0.018)
faixa_glifos(2.5, 2.88, 32, math.pi / 32, seed=2, escala=0.85)
circ(2.47, 0.012)
circ(2.10, 0.02)
# heptagrama {7/3} inscrito
pts = [P(2.02, math.pi / 2 + 2 * math.pi * k / 7) for k in range(7)]
for k in range(7):
    linha(pts[k], pts[(k + 3) % 7], 0.022)
for k in range(7):   # pequenos círculos nas pontas
    c = pts[k]; rr = 0.07 * PPM
    dr.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), outline=255, width=int(0.016 * PPM))
circ(1.08, 0.022); circ(1.0, 0.01)
# sigilo central: olho rúnico
circ(0.62, 0.02)
for k in range(12):
    a = 2 * math.pi * k / 12
    linha(P(0.66, a), P(0.8 if k % 3 == 0 else 0.72, a), 0.016)
dr.arc((cx - 0.5 * PPM, cy - 0.28 * PPM, cx + 0.5 * PPM, cy + 0.42 * PPM), 200, 340, fill=255, width=int(0.022 * PPM))
dr.arc((cx - 0.5 * PPM, cy - 0.42 * PPM, cx + 0.5 * PPM, cy + 0.28 * PPM), 20, 160, fill=255, width=int(0.022 * PPM))
rr = 0.11 * PPM; dr.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=255)
linha(P(0.42, math.pi / 2), P(0.2, math.pi / 2), 0.02); linha(P(0.42, -math.pi / 2), P(0.2, -math.pi / 2), 0.02)

mand = img.resize((N, N), Image.LANCZOS)
mand.save(OUTDIR + "/runas_mandala.png")
print("mandala ok")

# ---------------- textura de brilho na projeção do palco ----------------
M = np.asarray(mand, dtype=np.float32) / 255.0
X0, X1 = -848, 848
d_far = D + CIRC_C[1] + CIRC_R + 0.1; d_near = D + CIRC_C[1] - CIRC_R - 0.1
Y0 = int(math.floor(y_chao_de_f(D / d_far))) - 4; Y1 = int(math.ceil(y_chao_de_f(D / d_near))) + 4
S = 3
W, H = (X1 - X0) * S, (Y1 - Y0) * S
xs = X0 + (np.arange(W) + 0.5) / S
ys = Y0 + (np.arange(H) + 0.5) / S
f = (ys - YH) / EYE_PX
Yw = D / f - D
Xw = xs[None, :] / (PXM * f[:, None])
dx = Xw - CIRC_C[0]; dy = Yw[:, None] - CIRC_C[1]
u = (dx + MANDALA_EXT) / (2 * MANDALA_EXT) * N
v = (MANDALA_EXT - dy) / (2 * MANDALA_EXT) * N
ok = (u >= 0) & (u < N - 1) & (v >= 0) & (v < N - 1)
ui = np.clip(u, 0, N - 2); vi = np.clip(v, 0, N - 2)
i0 = ui.astype(int); j0 = vi.astype(int); fu = ui - i0; fv = vi - j0
val = (M[j0, i0] * (1 - fu) * (1 - fv) + M[j0, i0 + 1] * fu * (1 - fv) + M[j0 + 1, i0] * (1 - fu) * fv + M[j0 + 1, i0 + 1] * fu * fv)
val = np.where(ok & (np.hypot(dx, dy) < CIRC_R), val, 0.0)
R = Image.fromarray((val * 255).astype(np.uint8)).resize((W // S, H // S), Image.BOX)
G = R.filter(ImageFilter.GaussianBlur(5))
Ga = np.asarray(G, dtype=np.float32); Ga = np.clip(Ga / max(1.0, Ga.max()) * 1.6, 0, 1) * 255
ang = (np.arctan2(dy, dx) / (2 * math.pi) + 0.5)
B = Image.fromarray((ang * 255).astype(np.uint8)).resize((W // S, H // S), Image.NEAREST)
out = Image.merge("RGB", (R, Image.fromarray(Ga.astype(np.uint8)), B))
out.save(OUTDIR + "/runas_brilho.png")
json.dump({"x0": X0, "y0": Y0, "x1": X1, "y1": Y1}, open(OUTDIR + "/runas_brilho.json", "w"))
print("brilho ok", out.size, (X0, Y0, X1, Y1))
