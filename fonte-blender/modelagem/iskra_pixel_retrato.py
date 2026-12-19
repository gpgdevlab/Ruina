#!/usr/bin/env python3
"""Retratos PIXEL da ISKRA (mesmo caminho do ui_pixel_retrato.convert2, com recortes/brilho/tinta próprios).
Lê out/iskra/r_iskra.png (iskra_retrato.py) e grava pdm/assets/retratos/iskra_{96,64,32,24}.png.
uso: python3 iskra_pixel_retrato.py [dir_saida]"""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/ruina/work/scripts")
import ui_pixel_retrato as U   # só usa as funções; nada do módulo compartilhado é alterado em disco

SRC = "/home/ruina/work/out/iskra/r_iskra.png"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/ruina/pdm/assets/retratos"
CROPS = {"busto": (112, 84, 368), "cabeca": (184, 100, 212)}
GLOWSRC = SRC.replace(".png", "_glow.png")   # 2º passe do iskra_retrato.py: só a emissão das fendas
CID = "iskra"
U.GLOW[CID] = [(220, 110, 20), (255, 186, 64), (255, 240, 190)]
U.INKC[CID] = (30, 18, 8)
U.CHROMA[CID] = 1.4
_glow_orig = U.glow_mask


def glow_mask(arr, cid):
    if cid != CID: return _glow_orig(arr, cid)
    return ((arr[..., 4] > 0.25) & (arr[..., 3] > 0.5)).astype(np.float32)   # canal 5 = mapa das fendas


U.glow_mask = glow_mask


def olhos(img, G):
    """fendas: linha ciano com cavidade escura em cima/embaixo (na máscara branca o brilho sozinho some)."""
    on = img[..., 3] > 0
    gl = (G > 0.12) & on
    if not gl.any(): return img
    pad = np.pad(gl, 1)
    viz = (pad[:-2, 1:-1] | pad[2:, 1:-1]) & ~gl & on                   # acima/abaixo
    pontas = (pad[1:-1, :-2] | pad[1:-1, 2:]) & ~gl & on & ~viz        # extremidades
    out = img.copy()
    out[viz, :3] = (48, 30, 16); out[pontas, :3] = (96, 66, 40)
    out[gl, :3] = (255, 150, 40)
    out[gl & (G > 0.45), :3] = (255, 228, 150)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    im = Image.open(SRC); a = np.asarray(im).astype(np.float32)
    arr = a / (65535.0 if a.max() > 255 else 255.0)
    g = np.asarray(Image.open(GLOWSRC)).astype(np.float32); g = g / (65535.0 if g.max() > 255 else 255.0)
    arr = np.concatenate([arr, g[..., :3].max(-1)[..., None]], -1)
    for tipo, box in CROPS.items():
        for n in U.SIZES[tipo]:
            col, A, G = U.reduce(arr, box, n, CID)
            img = U.convert2(CID, col, A, G, n)
            img = olhos(img, G)
            Image.fromarray(img, "RGBA").save(f"{OUT}/{CID}_{n}.png")
            print("ok", CID, n, "brilho px:", int((G > 0.14).sum()))


if __name__ == "__main__":
    main()
