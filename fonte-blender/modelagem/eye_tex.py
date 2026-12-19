# Textura do olho (esfera UV: topo da imagem = polo da frente)
import numpy as np
from PIL import Image
S = 256
y, x = np.mgrid[0:S, 0:S].astype(float)
theta = (y + 0.5) / S * 180.0          # graus a partir do polo da frente
phi = (x + 0.5) / S * 2 * np.pi
rng = np.random.default_rng(3)
img = np.zeros((S, S, 3))
sclera = np.array([0.86, 0.83, 0.78])
img[:] = sclera
# veias leves longe da íris
veins = (np.sin(phi * 37 + rng.normal(0, 1, (S, S)).cumsum(0) * 0.05) > 0.97) & (theta > 45)
img[veins] = [0.8, 0.55, 0.52]
# sombra perto da íris (limbo)
lim = np.clip((theta - 29) / 12, 0, 1)
img = img * (0.85 + 0.15 * lim[..., None])
iris = theta < 29
stri = 0.5 + 0.5 * np.sin(phi * 48 + np.sin(phi * 7) * 2)
base = np.array([0.16, 0.08, 0.035]); light = np.array([0.32, 0.18, 0.07])
t = (theta / 29)
col = base[None, None] + (light - base)[None, None] * (stri * (0.4 + 0.6 * np.sin(np.clip(t, 0, 1) * np.pi)))[..., None]
ring = np.clip((t - 0.82) / 0.18, 0, 1)[..., None]
col = col * (1 - 0.7 * ring)
img[iris] = col[iris]
img[theta < 9.5] = [0.015, 0.012, 0.01]
Image.fromarray((np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save("out/tex/eye.png")
print("ok")
