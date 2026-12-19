"""Mapas normais (OpenGL/glTF) a partir das alturas assadas."""
import numpy as np
from PIL import Image
T = "/home/ruina/work/out/ysolde/tex/"
for name, k in (("armor", 1.2), ("gibao", 2.0)):
    h = np.asarray(Image.open(T + f"{name}_height.png").convert("L")).astype(np.float32) / 255.0
    for _ in range(2):  # suaviza a quantização de 8 bits
        for ax in (0, 1):
            h = (np.roll(h, -1, ax) + h + np.roll(h, 1, ax)) / 3.0
    du = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dv = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    n = np.dstack([-du * k * 20, -dv * k * 20, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).clip(0, 255).astype(np.uint8)).save(T + f"{name}_normal.png")
    print(name, "ok")
