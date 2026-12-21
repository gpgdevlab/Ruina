"""O olho de perto saía com a íris virada para trás: troca o lado do branco e da íris (e acende o olho no de 24)."""
import os
from PIL import Image
C = {".": None, "k": (10, 12, 20), "w": (255, 255, 255), "a": (80, 160, 236), "b": (36, 110, 196), "s": (84, 22, 16), "p": (224, 158, 122)}
R = {96: (49, 33, ["kkkkkkkk", "kwwaabbk", ".wwaabb.", "..wabb..", ], ), 64: (33, 22, ["kkkkk", "wwabk", ".wab."]), 32: (17, 16, ["kkkk", ".wb."]), 24: (13, 12, ["wb", ])}
for n, (x0, y0, L) in R.items():
    p = "retratos/thor_%d.png" % n; im = Image.open(p).convert("RGBA")
    for j, l in enumerate(L):
        for i, c in enumerate(l):
            if C[c]: im.putpixel((x0 + i, y0 + j), C[c] + (255,))
    if n == 24: im.putpixel((16, 12), C["b"] + (255,))
    im.save(p)
