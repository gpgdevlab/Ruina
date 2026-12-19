#!/usr/bin/env python3
"""Retratos pixel da Vespera a partir de out/vespera/r_vespera_v30.png (mesmo conversor dos retratos da Ysolde/Morrowen).
uso: python3 vespera_pixel_retrato.py [render.png] [dir_saida]"""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/ruina/work/scripts")
import pixelizar as PX
_argv = sys.argv; sys.argv = [_argv[0], '/tmp/vesp_uipr']
import ui_pixel_retrato as U
sys.argv = _argv

SRC = sys.argv[1] if len(sys.argv) > 1 else "/home/ruina/work/out/vespera/r_vespera.png"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/home/ruina/pdm/assets/retratos"
CROPS = {"busto": (6, 0, 506), "cabeca": (222, 50, 192)}
EYEBOX = (272, 110, 372, 180)  # x0,y0,x1,y1 no render: só os olhos brilham
SIZES = {"busto": [96, 64], "cabeca": [32, 24]}
U.GLOW["vespera"] = [(120, 130, 210), (200, 214, 255), (244, 248, 255)]
U.INKC["vespera"] = (12, 8, 30)
U.CHROMA["vespera"] = 1.7


def glow(arr):
    rgb = arr[..., :3]
    mx = rgb.max(-1); mn = rgb.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-4)
    m = (mx > 0.96) & (sat < 0.08) & (arr[..., 3] > 0.5)
    # só os olhos: região da máscara (não a penugem do colo)
    x0, y0, x1, y1 = EYEBOX
    keep = np.zeros_like(m); keep[y0:y1, x0:x1] = True
    return (m & keep).astype(np.float32)


def reduce(arr, box, n):
    x0, y0, s = box
    c = arr[y0:y0 + s, x0:x0 + s]
    gfull = glow(arr)[y0:y0 + s, x0:x0 + s]
    rgb = PX.srgb_to_lin(c[..., :3] * 255.0)
    al = c[..., 3:4]
    gm = gfull[..., None]
    pm = np.concatenate([rgb * al, al, gm], -1)
    k = s / n
    out = np.zeros((n, n, 5), np.float32)
    for j in range(n):
        for i in range(n):
            b = pm[int(j * k):int((j + 1) * k), int(i * k):int((i + 1) * k)]
            out[j, i] = b.reshape(-1, 5).mean(0)
    A = out[..., 3]
    return out[..., :3] / np.maximum(A[..., None], 1e-5), A, out[..., 4]


im = Image.open(SRC)
arr = np.asarray(im).astype(np.float32)
arr /= 65535.0 if arr.max() > 255 else 255.0
os.makedirs(OUT, exist_ok=True)
for tipo, box in CROPS.items():
    for n in SIZES[tipo]:
        col, A, G = reduce(arr, box, n)
        img = U.convert2("vespera", col, A, G, n)
        Image.fromarray(img, "RGBA").save(f"{OUT}/vespera_{n}.png")
        print("ok", n)
