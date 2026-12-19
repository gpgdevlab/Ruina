#!/usr/bin/env python3
"""Retratos PIXEL do VESSRA a partir do busto (vessra_retrato.py), com o mesmo conversor dos retratos da
Ysolde/Morrowen (ui_pixel_retrato.convert2: kmeans na cor, alfa binário, contorno 1 px). Só importa o módulo;
as tabelas por personagem são acrescentadas em memória.
uso: python3 vessra_pixel_retrato.py [dir_saida]"""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/ruina/work/scripts")
import ui_pixel_retrato as U

SRC = "/home/ruina/work/out/vessra/r_vessra.png"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/ruina/pdm/assets/retratos"
CROPS = {"busto": (100, 112, 372), "cabeca": (196, 128, 172)}
U.GLOW["vessra"] = [(170, 92, 18), (226, 150, 44), (252, 206, 120)]
U.INKC["vessra"] = (26, 14, 6)
U.CHROMA["vessra"] = 1.6
_gm = U.glow_mask


GBOX = (198, 236, 262, 332)   # (y0, y1, x0, x1) da cabeça no render: brasa só nos olhos, não nas braçadeiras
CUR = {}


def glow_mask(arr, cid):
    if cid != "vessra": return _gm(arr, cid)
    full = CUR["arr"]; y0, x0, s_ = CUR["box"][1], CUR["box"][0], CUR["box"][2]
    rgb = full[..., :3]; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = (r > 0.65) & (r - b > 0.15)
    reg = np.zeros_like(m); reg[GBOX[0]:GBOX[1], GBOX[2]:GBOX[3]] = True
    m = m & reg & (full[..., 3] > 0.5)
    return m[y0:y0 + s_, x0:x0 + s_].astype(np.float32)


def _old(arr):
    rgb = arr[..., :3]; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = (r > 0.72) & (g > 0.52) & (r - b > 0.2)                      # brasa (sai quase branca do render)       # brasa dos olhos
    return (m & (arr[..., 3] > 0.5)).astype(np.float32)


U.glow_mask = glow_mask


def main():
    a = np.asarray(Image.open(SRC)).astype(np.float32)
    arr = a / (65535.0 if a.max() > 255 else 255.0)
    os.makedirs(OUT, exist_ok=True)
    for tipo, box in CROPS.items():
        for n in U.SIZES[tipo]:
            CUR["arr"] = arr; CUR["box"] = box
            col, A, G = U.reduce(arr, box, n, "vessra")
            img = U.convert2("vessra", col, A, G, n)
            Image.fromarray(img, "RGBA").save(f"{OUT}/vessra_{n}.png")
            print("ok vessra", n)


if __name__ == "__main__":
    main()
