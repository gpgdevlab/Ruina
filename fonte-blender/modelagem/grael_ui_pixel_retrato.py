#!/usr/bin/env python3
"""Retratos pixel do GRAEL a partir de out/grael/ret/r_grael.png (reusa convert2 de ui_pixel_retrato só por import).
uso: python3 grael_ui_pixel_retrato.py [dir_saida]"""
import sys, os
import numpy as np
from PIL import Image
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/ruina/pdm/assets/retratos"
sys.argv = [sys.argv[0], OUT]
sys.path.insert(0, "/home/ruina/work/scripts")
import pixelizar as PX
import ui_pixel_retrato as U

SRC = "/home/ruina/work/out/grael/ret/r_grael.png"
CROPS = {"busto": (64, 64, 448), "cabeca": (176, 66, 230)}
U.GLOW["grael"] = [(70, 120, 200), (96, 170, 248), (200, 238, 255)]
U.INKC["grael"] = (8, 10, 22)
U.CHROMA["grael"] = 1.9


def glow_mask(c):
    rgb = c[..., :3]; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = (b > 0.78) & (g > 0.74) & (b >= r - 0.01) & (b >= g - 0.02)
    return (m & (c[..., 3] > 0.5)).astype(np.float32)


SLIT = (296, 150, 330, 240)  # janela da fenda do elmo no render 512 (idle, quadro 1)


def reduce(arr, box, n):
    x0, y0, s = box
    c = arr[y0:y0 + s, x0:x0 + s]
    rgb = PX.srgb_to_lin(c[..., :3] * 255.0)
    al = c[..., 3:4]
    gfull = glow_mask(arr); keep = np.zeros_like(gfull)
    keep[SLIT[1]:SLIT[3], SLIT[0]:SLIT[2]] = gfull[SLIT[1]:SLIT[3], SLIT[0]:SLIT[2]]
    pm = np.concatenate([rgb * al, al, keep[y0:y0 + s, x0:x0 + s][..., None]], -1)
    k = s / n
    out = np.zeros((n, n, 5), np.float32)
    for j in range(n):
        for i in range(n):
            out[j, i] = pm[int(j * k):int((j + 1) * k), int(i * k):int((i + 1) * k)].reshape(-1, 5).mean(0)
    A = out[..., 3]
    return out[..., :3] / np.maximum(A[..., None], 1e-5), A, out[..., 4]


def main():
    a = np.asarray(Image.open(SRC)).astype(np.float32)
    arr = a / (65535.0 if a.max() > 255 else 255.0)
    os.makedirs(OUT, exist_ok=True)
    for tipo, box in CROPS.items():
        for n in U.SIZES[tipo]:
            col, A, G = reduce(arr, box, n)
            img = U.convert2("grael", col, A, G, n)
            Image.fromarray(img, "RGBA").save(f"{OUT}/grael_{n}.png")
            print("ok grael", n)


if __name__ == "__main__":
    main()
