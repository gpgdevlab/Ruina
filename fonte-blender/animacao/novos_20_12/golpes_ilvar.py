"""ILVAR, o rastreador da aurora. Luta de lado, como quem mira: o arco vai em pé na frente do corpo e a mão livre fica recolhida no peito.
r = lado perto da câmera (a mão do arco), l = a outra. "c", "sp", "sr" = onde está o arco (veja golpes_kobar.py); "rl" = giro dele em volta do próprio eixo."""
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.06
G = {"pel": (0.0, 0.0, 0.870), "pr": (10, 7, 0), "ch": (4, 5, 0), "hd": (-10, -10, 0),
     "fr": (-0.30, -0.17, 0.135), "ftr": (26, 26, 0), "kr": (1.0, -0.45, 0.0), "tor": 24.0,
     "fl": (0.34, 0.15, 0.105), "ftl": (-6, 4, 0), "kl": (1.0, 0.25, 0.1), "tol": 4.0,
     "hr": (0.40, -0.20, 1.12), "er": (-0.5, -0.6, -0.6), "hl": (0.16, 0.12, 1.20), "el": (-0.4, 0.75, -0.5),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0,
     "c": (0.53, -0.17, 0.20), "sp": (78, 0), "sr": 0.0, "sl": 0.22, "two": 0.0, "rl": 0.0}
CR = D(G, pel=(-0.04, 0, 0.52), pr=(12, 24, 0), ch=(6, 16, 0), hd=(-10, -34, 0), fl=(0.33, 0.17, 0.10), ftl=(-6, 0, 0), kl=(1, .3, .45), tol=0.0, fr=(-0.34, -0.20, 0.145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0,
       hr=(0.42, -0.24, 0.84), hl=(0.20, 0.14, 0.86), c=(0.46, -0.17, 0.32), sp=(60, 0))
TUCK = D(G, pel=(0, 0, 1.08), pr=(14, 20, 0), ch=(6, 16, 0), hd=(-10, -30, 0), fl=(0.24, 0.16, 0.66), ftl=(-6, 30, 0), kl=(1, .2, .7), tol=0.0, fr=(-0.14, -0.19, 0.56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0,
         hr=(0.36, -0.24, 1.34), hl=(0.18, 0.14, 1.40), c=(0.40, -0.17, 0.27), sp=(60, 0))


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.1)
    # GUARDA: respira baixo; o arco balança um quadro depois do corpo
    a = add(G, pel=(.006, 0, -.026), pr=(0, 2, 0), ch=(0, 2, 0), hd=(0, -3, 0), c=(.004, 0, .010), sp=(-3, 0)); b = add(G, pel=(-.004, 0, .008), ch=(0, -2, 0), hd=(0, 1, 0), sp=(2, 0))
    M["idle"] = [(0, G), (4, a, "io"), (8, b, "io"), (12, add(a, pel=(0, 0, .008)), "io"), (16, G, "io")]
    return M
