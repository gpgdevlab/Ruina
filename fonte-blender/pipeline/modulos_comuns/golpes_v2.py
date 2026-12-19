"""Golpes base refeitos (17/12, rodada "golpes naturais") para os lutadores do posekit (Thallow e Vessra).

Mecânica: soco de frente (jab) com a mão de PERTO (lado do pé da frente), direto (cross) com a mão de LONGE girando
quadril e ombro (yaw+ = peito para a câmera), calcanhar de trás gira e sobe; chutes com a perna de trás (longe):
transfere o peso para o pé da frente, encolhe o joelho (câmara), estende, recolhe a câmara e só então pousa.
Todas as poses são absolutas no espaço do Thallow (o script da Vessra escala depois com SC).
"""


def golpes(G, add, mix, com_round=True):
    M = {}
    # ------------------------------------------------------------- JAB: mão de perto, rápido, pé da frente desliza
    ja = add(G, pel=(-0.02, 0.0, -0.012), pr=(4, 0, 0), ch=(3, 0, 0), hr=(-0.07, 0.0, 0.07))
    js = dict(G)
    js.update({"pel": (0.07, 0.0, 0.745), "pr": (16, 18, 0), "ch": (0, 16, 0), "hd": (-2, -10, 0),
               "hr": (1.00, -0.13, 1.24), "er": (0.0, -0.6, -0.8), "twr": -70.0,
               "hl": (0.38, 0.06, 1.29), "el": (-0.3, 0.5, -0.8),
               "fr": (0.37, -0.19, 0.075), "kr": (1.0, -0.35, 0.3),
               "fl": (-0.27, 0.15, 0.10), "ftl": (-25, 38, 0), "tol": 38.0})
    jr = add(mix(js, G, 0.6), hr=(-0.05, 0.0, 0.05))
    M["jab"] = [(1, G), (3, ja, "out"), (5, mix(ja, js, 0.5), "lin"), (7, js, "out3"), (9, add(js, hr=(0.02, 0, -0.01)), "lin"), (12, jr, "io"), (16, G, "io")]
    # ------------------------------------------------------------- CROSS: mão de longe, quadril e ombro giram
    cl = dict(G)
    cl.update({"pel": (-0.05, 0.0, 0.73), "pr": (16, 12, 0), "ch": (2, 10, 0), "hd": (-4, -4, 0),
               "hl": (0.10, 0.10, 1.25), "el": (-0.4, 0.5, -0.8),
               "hr": (0.44, -0.20, 1.17),
               "fl": (-0.30, 0.15, 0.10), "ftl": (-30, 8, 0), "tol": 8.0, "kl": (1.0, 0.35, -0.2)})
    cd = dict(G)
    cd.update({"pel": (0.13, 0.0, 0.72), "pr": (52, 20, 0), "ch": (26, 18, 0), "hd": (-14, -64, 0),
               "hl": (1.22, -0.04, 1.22), "el": (0.0, 0.4, -1.0), "twl": -80.0,
               "hr": (0.36, -0.26, 1.24), "er": (-0.3, -0.6, -0.8),
               "fr": (0.40, -0.19, 0.075), "kr": (1.0, -0.3, 0.4),
               "fl": (-0.20, 0.13, 0.11), "ftl": (-5, 45, 0), "tol": 45.0, "kl": (1.0, 0.0, 0.2)})
    M["cross"] = [(1, G), (4, cl, "io"), (5, mix(cl, cd, 0.5), "lin"), (7, cd, "out3"), (9, add(cd, hl=(0.02, 0, -0.01)), "lin"), (13, mix(cd, G, 0.45), "io"), (17, mix(cd, G, 0.85), "io"), (22, G, "io")]
    # ------------------------------------------------------------- KICK_FRONT: perna de trás, peso à frente, câmara
    kw = dict(G)
    kw.update({"pel": (0.06, 0.0, 0.80), "pr": (24, 8, 0), "ch": (8, 10, 0),
               "fl": (-0.24, 0.15, 0.13), "ftl": (-20, 50, 0), "tol": 50.0})
    kc = dict(kw)
    kc.update({"pel": (0.04, 0.0, 0.84), "pr": (22, -2, 0), "ch": (6, 14, 0), "hd": (-6, -6, 0),
               "fl": (0.14, 0.12, 0.60), "ftl": (-10, 70, 0), "kl": (1.0, 0.1, 0.6), "tol": 10.0,
               "fr": (0.30, -0.19, 0.075), "kr": (1.0, -0.35, 0.2),
               "hl": (0.30, 0.12, 1.24), "hr": (0.34, -0.24, 1.12)})
    kx = dict(kc)
    kx.update({"pel": (0.09, 0.0, 0.85), "pr": (20, -14, 0), "ch": (4, 20, 0), "hd": (-6, -10, 0),
               "fl": (0.98, 0.06, 0.94), "ftl": (0, -5, 0), "kl": (0.0, 0.2, 1.0), "tol": 0.0,
               "hl": (0.10, 0.24, 1.08), "el": (-0.6, 0.5, -0.4), "hr": (0.36, -0.28, 1.24)})
    M["kick_front"] = [(1, G), (3, kw, "io"), (6, kc, "out"), (7, mix(kc, kx, 0.5), "lin"), (9, kx, "out3"), (12, add(kx, fl=(0.02, 0, 0.01)), "lin"), (15, kc, "io"), (19, mix(kc, G, 0.6), "io"), (24, G, "io")]
    if com_round:
        # --------------------------------------------------------- KICK_ROUND: (desenho da Vessra) encolhe e explode,
        # pé de apoio gira, tronco tomba para trás, braço de longe chicoteia para trás
        coil = dict(G)
        coil.update({"pel": (-0.04, 0.0, 0.72), "pr": (36, 18, 0), "ch": (14, 16, 0), "hd": (-8, -22, 0),
                     "fr": (0.30, -0.19, 0.075), "ftr": (-12, 0, 0), "kr": (1.0, -0.4, 0.3),
                     "fl": (-0.34, 0.16, 0.10), "ftl": (-30, 40, 0), "kl": (1.0, 0.35, -0.2), "tol": 40.0,
                     "hr": (0.30, -0.26, 1.06), "er": (-0.2, -0.6, -0.8), "hl": (0.18, 0.14, 1.10), "el": (-0.3, 0.6, -0.8)})
        ch_k = dict(coil)
        ch_k.update({"pel": (-0.02, 0.0, 0.86), "pr": (46, -4, -6), "ch": (16, 0, 0), "hd": (-12, -8, 0),
                     "fl": (0.10, 0.34, 0.78), "ftl": (-10, 55, 0), "kl": (0.4, 0.7, 0.6), "tol": 0.0,
                     "ftr": (35, 0, 0), "kr": (1, -0.5, 0.0),
                     "hl": (0.00, 0.34, 1.16), "el": (-0.5, 0.6, -0.3), "hr": (0.34, -0.28, 1.28)})
        ext = dict(ch_k)
        ext.update({"pel": (0.06, 0.0, 0.90), "pr": (50, -28, -14), "ch": (8, -10, 0), "hd": (-14, 20, 0),
                    "fl": (0.98, -0.04, 1.44), "ftl": (10, 15, 0), "kl": (0.0, 0.6, 0.8),
                    "ftr": (80, 0, 0), "kr": (1, -0.6, 0.1),
                    "hl": (-0.30, 0.36, 0.96), "el": (-0.6, 0.6, 0.0), "hr": (0.30, -0.32, 1.34)})
        thru = dict(ext)
        thru.update({"fl": (0.66, -0.30, 1.16), "pr": (54, -18, -10), "ch": (12, -6, 0), "ftr": (95, 0, 0),
                     "hl": (-0.20, 0.34, 1.02)})
        rech = dict(ch_k); rech.update({"fl": (0.14, 0.10, 0.70), "ftr": (60, 0, 0), "pel": (0.0, 0.0, 0.84)})
        M["kick_round"] = [(1, G), (4, coil, "out"), (7, mix(add(coil, pel=(0, 0, -0.02)), ch_k, 0.5), "io"), (9, ch_k, "out"), (11, mix(ch_k, ext, 0.5), "lin"), (13, ext, "out3"), (16, add(ext, fl=(0.02, -0.05, -0.02)), "lin"), (19, thru, "io"), (23, rech, "io"), (28, mix(rech, G, 0.6), "io"), (33, G, "io")]
    return M
