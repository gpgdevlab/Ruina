"""ZAHRAK, o guardião do poço. Quem vigia um lugar: base alta e quieta, a lâmina curta na frente e o balde pendurado do lado de cá, sempre balançando.
r = lado perto da câmera (a mão da corrente), l = a outra (a da lâmina). "c", "sp" = onde está a lâmina, contado da bacia, e para onde ela aponta (graus: para cima, para o lado de longe).
"bal" = onde está a alça do balde, contado do chão; "cl" = quanto de corrente saiu da mão; "bw" 0 = balde solto; "be"/"bew" = rumo do balde (do fundo para a alça) quando a corrente não decide sozinha."""
from posekit import add, mix
from golpes_comum import comuns, andar, D

K = 1.06
G = {"pel": (0.0, 0.0, 0.895), "pr": (6, 4, 0), "ch": (6, 3, 0), "hd": (-10, -6, 0),
     "fr": (-0.24, -0.17, 0.125), "ftr": (24, 18, 0), "kr": (1.0, -0.45, 0.0), "tor": 16.0,
     "fl": (0.30, 0.15, 0.105), "ftl": (-6, 2, 0), "kl": (1.0, 0.25, 0.1), "tol": 2.0,
     "hr": (0.02, -0.36, 1.06), "er": (-0.6, -0.7, -0.4), "hl": (0.46, 0.14, 1.26), "el": (0.1, 0.8, -0.6),
     "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
     "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0,
     "c": (0.44, 0.10, 0.36), "sp": (58, -6), "sr": 0.0, "sl": 0.0, "two": 0.0, "rl": 0.0,
     "bal": (0.0, -0.42, 0.64), "cl": 0.20, "bw": 1.0}
CR = D(G, pel=(-0.04, 0, 0.55), pr=(8, 20, 0), ch=(6, 14, 0), hd=(-10, -28, 0), fl=(0.31, 0.17, 0.10), ftl=(-6, 0, 0), kl=(1, .3, .45), tol=0.0, fr=(-0.32, -0.20, 0.145), ftr=(26, 44, 0), kr=(1, -.5, -.5), tor=44.0,
       hr=(0.02, -0.42, 0.80), c=(.42, .10, .30), sp=(56, -6), bal=(-.02, -.48, .44), cl=.20)
TUCK = D(G, pel=(0, 0, 1.08), pr=(14, 18, 0), ch=(6, 14, 0), hd=(-10, -28, 0), fl=(0.24, 0.16, 0.66), ftl=(-6, 30, 0), kl=(1, .2, .7), tol=0.0, fr=(-0.14, -0.19, 0.56), ftr=(12, 50, 0), kr=(1, -.25, .45), tor=0.0,
         hr=(0.04, -0.38, 1.30), c=(.40, .10, .30), sp=(60, -6), bal=(-.10, -.44, .92), cl=.20)


def moves(h):
    M = comuns(h, G, CR, TUCK, K, recuo=1.1)
    a = add(G, pel=(.004, 0, -.022), pr=(0, 2, 0), ch=(0, 2, 0), hd=(0, -3, 0), c=(.004, 0, .008), sp=(-3, 0), hr=(.006, 0, -.022), bal=(.045, 0, -.018)); b = add(G, pel=(-.003, 0, .006), ch=(0, -2, 0), hd=(0, 1, 0), sp=(2, 0), bal=(-.040, 0, .004))
    M["idle"] = [(0, G), (4, a, "io"), (8, add(G, pel=(0, 0, -.006), bal=(0, 0, -.006)), "io"), (12, b, "io"), (16, G, "io")]
    return M


EXTRA = {"walk_fwd": andar(G, False, .24, .08, 22.0, 4), "walk_back": andar(G, True, .24, .075, 24.0)}
PROPS = {}
