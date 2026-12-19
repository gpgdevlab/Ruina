"""Gera a faixa de runas (16 glifos angulares) em out/ysolde/tex/runes.png"""
import random
from PIL import Image, ImageDraw, ImageFilter
random.seed(11)
C = 256; NG = 16
im = Image.new("L", (C * NG, C), 0); d = ImageDraw.Draw(im)
W = 20
for g in range(NG):
    x0 = g * C
    cx = x0 + C // 2
    top, bot = 40, C - 40
    pts = lambda *xy: [(x0 + x * C, y * C) for x, y in zip(xy[0::2], xy[1::2])]
    # haste principal
    sx = random.choice([0.38, 0.5, 0.62])
    d.line(pts(sx, 0.16, sx, 0.84), fill=255, width=W)
    n = random.randint(1, 3)
    for k in range(n):
        kind = random.choice(["diag", "chev", "branch", "hook", "cross"])
        y = random.choice([0.22, 0.35, 0.5, 0.62])
        s = random.choice([-1, 1])
        if kind == "diag": d.line(pts(sx, y, sx + 0.24 * s, y + 0.2), fill=255, width=W)
        elif kind == "chev": d.line(pts(sx - 0.2, y, sx, y + 0.14, sx + 0.2, y), fill=255, width=W, joint="curve")
        elif kind == "branch": d.line(pts(sx, y + 0.12, sx + 0.22 * s, y - 0.06), fill=255, width=W)
        elif kind == "hook": d.line(pts(sx, y, sx + 0.18 * s, y + 0.1, sx, y + 0.2), fill=255, width=W, joint="curve")
        else: d.line(pts(sx - 0.18, y + 0.06, sx + 0.18, y - 0.06), fill=255, width=W)
    if random.random() < 0.35:
        r = 0.07 * C; cy = random.choice([0.2, 0.8]) * C
        d.ellipse((x0 + sx * C - r, cy - r, x0 + sx * C + r, cy + r), outline=255, width=W - 6)
im = im.filter(ImageFilter.GaussianBlur(2.2))
im.resize((C * NG // 2, C // 2), Image.LANCZOS).save("/home/ruina/work/out/ysolde/tex/runes.png")
print("ok")
