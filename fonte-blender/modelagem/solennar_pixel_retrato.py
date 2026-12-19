#!/usr/bin/env python3
"""Retratos PIXEL do SOLENNAR (mesmo caminho do ui_pixel_retrato.convert2, com recortes/brilho/tinta próprios).
Lê out/solennar/r_solennar.png (+ _glow.png do solennar_retrato.py) e grava retratos/solennar_{96,64,32,24}.png.
uso: python3 solennar_pixel_retrato.py [dir_saida]"""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/ruina/work/scripts")
import ui_pixel_retrato as U   # só usa as funções; nada do módulo compartilhado é alterado em disco

SRC = "/home/ruina/work/out/solennar/r_solennar.png"
GLOWSRC = SRC.replace(".png", "_glow.png")
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/ruina/pdm/assets/retratos"
CID = "solennar"
CROPS = {"busto": (60, 0, 452), "cabeca": (150, 0, 250)}
U.GLOW[CID] = [(104, 46, 186), (176, 108, 255), (238, 214, 255)]
U.INKC[CID] = (8, 5, 20)
U.CHROMA[CID] = 1.7
_glow_orig = U.glow_mask


def glow_mask(arr, cid):
    if cid != CID: return _glow_orig(arr, cid)
    return ((arr[..., 4] > 0.93) & (arr[..., 3] > 0.5)).astype(np.float32)


U.glow_mask = glow_mask


def main():
    os.makedirs(OUT, exist_ok=True)
    a = np.asarray(Image.open(SRC)).astype(np.float32)
    arr = a / (65535.0 if a.max() > 255 else 255.0)
    g = np.asarray(Image.open(GLOWSRC)).astype(np.float32); g = g / (65535.0 if g.max() > 255 else 255.0)
    arr = np.concatenate([arr, g[..., :3].max(-1)[..., None]], -1)
    for tipo, box in CROPS.items():
        for n in U.SIZES[tipo]:
            col, A, G = U.reduce(arr, box, n, CID)
            img = U.convert2(CID, col, A, G, n)
            Image.fromarray(img, "RGBA").save(f"{OUT}/{CID}_{n}.png")
            print("ok", CID, n, "brilho px:", int((G > 0.14).sum()))


if __name__ == "__main__":
    main()
