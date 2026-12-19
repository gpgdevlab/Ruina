#!/usr/bin/env python3
"""Retratos pixel do Odrane (mesmo processo e enquadramento de ui_pixel_retrato.py: busto 96/64, cabeça 32/24).
Reaproveita as funções de lá (só leitura) com a cor de brilho verde-água.
uso: python3 odrane_pixel_retrato.py [dir_saida]"""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/ruina/work/scripts")
import ui_pixel_retrato as U

SRC = "/home/ruina/work/out/odrane/retrato/r_odrane.png"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/ruina/work/out/odrane/retrato"
CROPS = {"busto": (72, 62, 420), "cabeca": (126, 66, 232)}
os.makedirs(OUT, exist_ok=True)
U.GLOW["odrane"] = [(22, 146, 128), (78, 230, 198), (204, 255, 236)]
U.INKC["odrane"] = (4, 8, 14)
U.CHROMA["odrane"] = 1.9


def glow_mask(arr, cid):
    rgb = arr[..., :3]; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = (g > 0.42) & (g > r + 0.22) & (b > r + 0.12)
    return (m & (arr[..., 3] > 0.5)).astype(np.float32)


U.glow_mask = glow_mask


def main():
    a = np.asarray(Image.open(SRC)).astype(np.float32)
    arr = a / (65535.0 if a.max() > 255 else 255.0)
    for tipo, box in CROPS.items():
        for n in U.SIZES[tipo]:
            col, A, G = U.reduce(arr, box, n, "odrane")
            col = col * 0.42
            img = U.convert2("odrane", col, A, G, n)
            Image.fromarray(img, "RGBA").save(f"{OUT}/odrane_{n}.png")
            print("ok", n)


if __name__ == "__main__":
    main()
