"""Pinta o pano das bandeiras do templo: martelo sobre chama em ocre, sobre vermelho gasto. Grava assets/bandeira.jpg."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
L, A = 512, 2048; R = np.random.default_rng(7); AQUI = os.path.dirname(os.path.abspath(__file__))


def ruido(n, s): return np.asarray(Image.fromarray((R.random((max(2, A // n), max(2, L // n))) * 255).astype(np.uint8)).resize((L, A), Image.BICUBIC), float)[..., None] / 255 * s


img = Image.new("L", (L * 2, A * 2)); d = ImageDraw.Draw(img); c = L
[d.rectangle([m, m, L * 2 - m, A * 2 - m], outline=255, width=w) for m, w in ((44, 12), (76, 5))]
def chama(cx, base, w, h, cor):   # três línguas, em traço cheio
    t = np.linspace(0, 1, 60); f = lambda s: [(cx + s * w * np.sin(np.pi * k ** .72) * (1 - .35 * k) + w * .22 * np.sin(k * 7) * k, base - h * k) for k in t]; d.polygon(f(1) + f(-1)[::-1], fill=cor)
y = 2350; chama(c, y, 250, 900, 255); chama(c - 170, y, 120, 520, 255); chama(c + 170, y, 120, 520, 255); chama(c, y - 30, 130, 520, 0)
d.rectangle([c - 26, y - 420, c + 26, y + 520], fill=255); d.rounded_rectangle([c - 190, y - 560, c + 190, y - 380], 26, fill=255); d.rectangle([c - 190, y - 500, c + 190, y - 488], fill=0)   # martelo
for k in range(9): yy = 420 + k * 120; d.line([(c - 130, yy), (c, yy + 60), (c + 130, yy)], fill=255, width=16)
for k in range(5): yy = 3180 + k * 120; d.line([(c - 130, yy + 60), (c, yy), (c + 130, yy + 60)], fill=255, width=16)
m = np.asarray(img.resize((L, A), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.8)), float)[..., None] / 255
gasto = np.clip(ruido(9, 1) * .8 + ruido(40, 1) * .7 - .15, 0, 1); trama = .5 + .5 * (np.sin(np.arange(L) * 2.1)[None, :, None] * np.sin(np.arange(A) * 2.1)[:, None, None])
f = np.array([.44, .075, .06]) * (.72 + ruido(160, .4) + ruido(30, .22)) * (.90 + .14 * trama); o = np.array([.80, .56, .24]) * (.8 + ruido(24, .35)); q = f * (1 - m * np.clip(gasto * 1.5, .25, 1)) + o * m * np.clip(gasto * 1.5, .25, 1)
q *= 1 - .55 * np.clip((np.arange(A) / A - .72) / .28, 0, 1)[:, None, None] ** 1.5   # fuligem subindo da barra
Image.fromarray((np.clip(q, 0, 1) * 255).astype(np.uint8)).save(f"{AQUI}/../assets/bandeira.jpg", quality=88)
