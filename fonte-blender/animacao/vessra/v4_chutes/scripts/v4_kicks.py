"""Vessra v4 (19/12) — chutes refeitos no estilo dela: lutadora esguia, rápida e esquiva, que luta BAIXA e com
giros, adaga curva de osso na mão de perto (r). Os chutes saem de um corpo enrolado e baixo, como um bote:
 - kick_front: "Bote" — encolhe baixa, desliza o pé de trás e solta um chute lateral de calcanhar com a perna da
   frente, na altura da barriga; o tronco deita para trás como contrapeso e a adaga fica apontada na frente do rosto.
 - kick_round: "Ferrão" — passo de troca, o joelho de perto sobe ao peito, a perna estica para o alto (pé acima
   da cabeça) e desce como um ferrão de calcanhar na altura da cabeça; o tronco dobra para a frente junto.
 - crouch_kick: "Varrida da Duna" — cai bem baixa, peito para a frente sobre o joelho, a mão de longe vai ao chão
   e a adaga sobe atrás das costas (cauda de escorpião); a perna de perto varre esticada rente ao chão.
 - jump_kick: "Mergulho" — no ar, o joelho de longe vai ao peito e a perna de perto desce esticada em diagonal
   forte, o tronco inclinado para trás: o corpo todo vira uma flecha apontada para baixo e para a frente.
Mesmas convenções de v3_poses (quadros do jogo, f/l/u, lado de perto = r). Mesma quantidade de quadros de v3."""
from v3_posekit import add, mix


def _lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def apply(M, h, G, CR, TUCK):
    # ================================================================ CHUTE FRONTAL "Bote" (12 quadros)
    # f0 G -> f1 enrola baixo -> f2 desliza o pé de trás, joelho da frente começa a subir -> f3 câmara (joelho
    # alto, calcanhar virado para o alvo; o Nado entra aqui, ~2,6) -> f4 chute lateral esticado -> f5-6 segura
    # -> f7 recolhe -> f8 pé desce à frente -> f9-11 volta à guarda
    b1 = dict(G)
    b1.update({"pel": (0.03, 0.0, 0.69), "pr": (12, 20, 0), "ch": (2, 14, 0), "hd": (-2, -30, 0),
               "fr": (0.29, -0.17, 0.075), "kr": (1.0, -0.22, 0.35),
               "fl": (-0.18, 0.14, 0.095), "kl": (1.0, 0.22, 0.1), "ftl": (-28, 20, 0), "tol": 20.0,
               "hr": (0.40, -0.22, 0.99), "hl": (0.26, 0.04, 1.10)})
    b2 = dict(b1)
    b2.update({"pel": (0.08, 0.0, 0.70), "pr": (12, 6, 0), "ch": (2, 6, 0), "hd": (-2, -14, 0),
               "fr": (0.30, -0.17, 0.20), "ftr": (-10, 10, 0), "kr": (1.0, -0.15, 0.6),
               "fl": (-0.06, 0.14, 0.095), "ftl": (-22, 0, 0), "tol": 0.0, "kl": (1.0, 0.2, 0.2),
               "hr": (0.34, -0.23, 1.04), "hl": (0.17, 0.05, 1.04)})
    bc = dict(b2)   # câmara: joelho alto na frente do peito, pé recolhido junto ao joelho de apoio
    bc.update({"pel": (0.11, 0.0, 0.73), "pr": (12, -10, 0), "ch": (2, -4, 0), "hd": (0, 6, 0),
               "fr": (0.18, -0.17, 0.48), "ftr": (-10, -40, 0), "kr": (1.0, -0.1, 0.7), "tor": 0.0,
               "fl": (0.0, 0.14, 0.095), "ftl": (-20, 0, 0), "kl": (1.0, 0.2, 0.25),
               "hr": (0.26, -0.24, 1.11), "er": (-0.1, -0.6, -0.8), "hl": (0.06, 0.06, 1.00), "el": (-0.4, 0.5, -0.6)})
    bx = dict(bc)   # extensão: perna da frente reta, calcanhar na altura da barriga; tronco deita para trás
    bx.update({"pel": (0.12, 0.0, 0.75), "pr": (12, -28, 0), "ch": (2, -8, 0), "hd": (0, 26, 0),
               "ftr": (-10, -75, 0),
               "hr": (0.16, -0.24, 1.16), "er": (-0.2, -0.6, -0.7), "twr": -20.0,
               "hl": (-0.08, 0.08, 0.96), "el": (-0.5, 0.4, -0.5)})
    bx = h.kick(bx, "r", 1.0, 0.24, 1.08, lat=-0.17)
    bo = add(bx, pel=(0.015, 0, 0), pr=(0, -1, 0)); bo = h.kick(bo, "r", 1.0, 0.20, 1.08, lat=-0.17)
    b6 = add(bo, pel=(-0.01, 0, 0), pr=(0, 2, 0), hd=(0, -2, 0))
    b6 = h.kick(b6, "r", 1.0, 0.27, 1.06, lat=-0.17)
    br = dict(bc); br.update({"fr": (0.22, -0.17, 0.44), "pr": (12, -14, 0), "hd": (0, 10, 0),
                              "hr": (0.20, -0.24, 1.14), "hl": (-0.02, 0.07, 0.98)})
    bd = dict(b2); bd.update({"fr": (0.36, -0.17, 0.10), "ftr": (-12, 0, 0), "kr": (1.0, -0.2, 0.3),
                              "pel": (0.10, 0.0, 0.71), "pr": (12, 4, 0), "ch": (2, 4, 0), "hd": (-2, -10, 0),
                              "fl": (-0.04, 0.14, 0.095),
                              "hr": (0.30, -0.23, 1.07), "hl": (0.10, 0.05, 1.04)})
    be = mix(bd, G, 0.4); be["fr"] = (0.32, -0.17, 0.075); be["fl"] = (-0.15, 0.14, 0.095)
    bf = mix(bd, G, 0.75); bf["fr"] = (0.30, -0.17, 0.075); bf["fl"] = (-0.24, 0.14, 0.095)
    M["kick_front"] = [(0, G), (1, b1, "io"), (2, b2, "io"), (3, bc, "out"), (4, bx, "out3"), (5, bo, "lin"),
                       (6, b6, "lin"), (7, br, "io"), (8, bd, "io"), (9, be, "io"), (10, bf, "io"), (11, G, "io")]

    # ================================================================ CHUTE ALTO "Ferrão" (17 quadros)
    # f1-3 passo de troca (pé de trás vem para baixo da bacia) -> f4 joelho de perto ao peito -> f5 perna sobe ->
    # f6 perna reta para o alto, pé acima da cabeça, tronco para trás -> f7 desce como ferrão: calcanhar na altura
    # da cabeça, perna reta, tronco dobra para a frente (ativo) -> f8 continua descendo, joelho solta -> f9-10 pé
    # desce à frente -> f11-16 volta à guarda
    s1 = dict(G)
    s1.update({"pel": (0.03, 0.0, 0.71), "pr": (12, 16, 0), "ch": (2, 10, 0), "hd": (-2, -26, 0),
               "fl": (-0.14, 0.14, 0.10), "ftl": (-25, 20, 0), "tol": 20.0, "kr": (1.0, -0.22, 0.3),
               "hr": (0.40, -0.22, 1.02), "hl": (0.27, 0.04, 1.14)})
    s2 = dict(s1)
    s2.update({"pel": (0.08, 0.0, 0.72), "pr": (12, 10, 0), "ch": (2, 8, 0), "hd": (-2, -18, 0),
               "fl": (0.00, 0.14, 0.12), "ftl": (-20, 10, 0), "tol": 10.0, "kl": (1.0, 0.2, 0.2),
               "hr": (0.38, -0.22, 1.04), "hl": (0.22, 0.05, 1.12)})
    s3 = dict(s2)   # pé de trás chegou embaixo da bacia: vira apoio
    s3.update({"pel": (0.12, 0.0, 0.75), "pr": (12, 4, 0), "ch": (2, 4, 0), "hd": (-2, -10, 0),
               "fl": (0.09, 0.14, 0.095), "ftl": (-15, 0, 0), "tol": 0.0, "kl": (1.0, 0.18, 0.1),
               "fr": (0.32, -0.17, 0.14), "kr": (1.0, -0.15, 0.4),
               "hr": (0.36, -0.22, 1.08), "hl": (0.17, 0.06, 1.10)})
    s4 = dict(s3)   # joelho ao peito
    s4.update({"pel": (0.13, 0.0, 0.78), "pr": (12, -4, 0), "ch": (2, 0, 0), "hd": (-2, -2, 0),
               "fr": (0.30, -0.17, 0.62), "ftr": (-10, 30, 0), "kr": (0.6, -0.1, 1.0),
               "hr": (0.30, -0.23, 1.14), "hl": (0.12, 0.06, 1.10)})
    s5 = dict(s4)   # perna sobe abrindo
    s5.update({"pel": (0.145, 0.0, 0.80), "pr": (12, -10, 0), "ch": (2, -4, 0), "hd": (0, 6, 0),
               "fr": (0.42, -0.17, 1.05), "ftr": (-10, -10, 0), "kr": (0.0, -0.1, 1.0),
               "hr": (0.24, -0.24, 1.18), "hl": (0.04, 0.07, 1.06)})
    s6 = dict(s5)   # perna reta para o alto, pé acima da cabeça
    s6.update({"pel": (0.155, 0.0, 0.82), "pr": (12, -14, 0), "ch": (2, -6, 0), "hd": (0, 12, 0),
               "ftr": (-10, -30, 0), "kr": (-1.0, -0.1, 0.2),
               "hr": (0.20, -0.25, 1.20), "hl": (-0.02, 0.08, 1.04)})
    s6 = h.kick(s6, "r", 0.30, 1.0, 1.08, lat=-0.17)
    s7 = dict(s6)   # ferrão: desce com o calcanhar na altura da cabeça, tronco dobra para a frente
    s7.update({"pel": (0.19, 0.0, 0.80), "pr": (12, -2, 0), "ch": (2, 4, 0), "hd": (-2, -6, 0),
               "ftr": (-10, -60, 0),
               "hr": (0.30, -0.24, 1.10), "hl": (0.04, 0.07, 0.96)})
    s7 = h.kick(s7, "r", 1.0, 0.72, 1.08, lat=-0.17)
    s7b = add(s7, pel=(-0.03, 0, -0.01), pr=(0, 3, 0), ch=(0, 2, 0)); s7b = h.kick(s7b, "r", 1.0, 0.64, 1.08, lat=-0.17)
    s8 = dict(s7b)  # continua descendo, joelho solta
    s8.update({"pel": (0.21, 0.0, 0.77), "pr": (12, 8, 0), "ch": (2, 8, 0), "hd": (-2, -14, 0),
               "fr": (0.62, -0.17, 0.62), "ftr": (-10, -20, 0), "kr": (1.0, -0.1, 0.6),
               "hr": (0.34, -0.23, 1.06), "hl": (0.12, 0.06, 1.00)})
    s9 = dict(s8)
    s9.update({"pel": (0.21, 0.0, 0.74), "pr": (12, 12, 0), "ch": (2, 8, 0), "hd": (-2, -18, 0),
               "fr": (0.56, -0.17, 0.28), "ftr": (-10, 0, 0), "kr": (1.0, -0.2, 0.4),
               "hr": (0.36, -0.22, 1.04), "hl": (0.18, 0.05, 1.04)})
    s10 = dict(s9)  # pé desce à frente: base larga, baixa
    s10.update({"pel": (0.20, 0.0, 0.71), "pr": (12, 14, 0), "ch": (2, 8, 0), "hd": (-2, -20, 0),
                "fr": (0.52, -0.17, 0.075), "ftr": (-12, 0, 0), "kr": (1.0, -0.22, 0.3),
                "hr": (0.38, -0.22, 1.03), "hl": (0.22, 0.05, 1.08)})
    s11 = dict(s10); s11.update({"fl": (0.02, 0.14, 0.095), "pel": (0.16, 0.0, 0.72)})
    s12 = dict(s11); s12.update({"fl": (-0.08, 0.14, 0.11), "ftl": (-22, 15, 0), "tol": 15.0, "pel": (0.12, 0.0, 0.725),
                                 "fr": (0.44, -0.17, 0.075)})
    s13 = mix(s12, G, 0.35); s13["fl"] = (-0.17, 0.14, 0.10); s13["fr"] = (0.38, -0.17, 0.075)
    s14 = mix(s12, G, 0.65); s14["fl"] = (-0.24, 0.14, 0.095); s14["fr"] = (0.33, -0.17, 0.075)
    s15 = mix(s12, G, 0.88); s15["fl"] = (-0.27, 0.14, 0.095); s15["fr"] = (0.30, -0.17, 0.075)
    M["kick_round"] = [(0, G), (1, s1, "io"), (2, s2, "io"), (3, s3, "io"), (4, s4, "io"), (5, s5, "lin"),
                       (6, s6, "out"), (7, s7, "in"), (8, s7b, "lin"), (9, s8, "io"), (10, s9, "io"), (11, s10, "io"),
                       (12, s11, "io"), (13, s12, "io"), (14, s13, "io"), (15, s14, "io"), (16, G, "io")]

    # ================================================================ RASTEIRA "Varrida da Duna" (11 quadros)
    v1 = dict(CR)
    v1.update({"pel": (-0.03, 0.0, 0.435), "pr": (12, 30, 0), "kl": (1.0, 0.2, -0.5), "ch": (2, 16, 0), "hd": (-2, -42, 0),
               "hr": (0.30, -0.22, 0.86), "er": (-0.3, -0.6, -0.5),
               "hl": (0.36, 0.06, 0.80), "el": (-0.4, 0.6, -0.4)})
    v2 = dict(v1)
    v2.update({"pel": (-0.02, 0.0, 0.43), "pr": (12, 38, 0), "kl": (1.0, 0.2, -0.3), "ch": (2, 18, 0), "hd": (-2, -50, 0),
               "fr": (0.20, -0.19, 0.10), "kr": (0.6, -0.05, 1.0), "ftr": (-10, 20, 0),
               "hr": (0.24, -0.24, 0.90), "er": (-0.8, -0.5, 0.0),
               "hl": (0.40, 0.07, 0.69), "fistl": 0.0, "clawl": 1.0})
    v3_ = dict(v2)
    v3_.update({"pel": (0.0, 0.0, 0.425), "pr": (12, 44, 0), "kl": (1.0, 0.2, -0.1), "ch": (2, 18, 0), "hd": (-2, -56, 0),
                "fr": (0.55, -0.19, 0.10), "kr": (0.3, -0.05, 1.0), "ftr": (-10, 0, 0),
                "hr": (0.20, -0.26, 0.90), "er": (-1.0, -0.4, 0.3), "twr": 20.0,
                "hl": (0.44, 0.08, 0.57)})
    vx = dict(v3_)  # perna de perto reta, rente ao chão; adaga alta atrás das costas
    vx.update({"pel": (0.03, 0.0, 0.42), "pr": (12, 47, 0), "kl": (1.0, 0.2, 0.0), "ch": (2, 16, 0), "hd": (-2, -56, 0),
               "ftr": (-10, 12, 0), "kr": (0, -0.05, 1.0),
               "hr": (0.24, -0.27, 0.86), "er": (-1.0, -0.4, 0.5), "twr": 30.0,
               "hl": (0.46, 0.08, 0.47)})
    vx = h.kick(vx, "r", 1.0, -0.40, 1.08, lat=-0.19)
    vxf = vx["fr"]; vx["fr"] = (vxf[0], vxf[1], max(0.085, vxf[2]))
    vo = dict(vx); vo["fr"] = (vx["fr"][0] - 0.02, -0.19, vx["fr"][2]); vo["hl"] = (0.46, 0.08, 0.44)
    vo2 = dict(vo); vo2["fr"] = (vx["fr"][0] - 0.05, -0.19, vx["fr"][2]); vo2["hl"] = (0.45, 0.08, 0.47)
    vr = mix(vo2, v3_, 0.55); vr["fr"] = (0.50, -0.19, 0.10); vr["kr"] = (0.4, -0.05, 1.0)
    vr = dict(v3_); vr["fr"] = (0.50, -0.19, 0.10); vr["kr"] = (0.4, -0.05, 1.0); vr["hl"] = (0.43, 0.08, 0.60)
    vr2 = dict(v2); vr2["fr"] = (0.30, -0.19, 0.10); vr2["kr"] = (0.6, -0.05, 1.0); vr2["hl"] = (0.37, 0.06, 0.69)
    vr3 = dict(v1); vr3["hl"] = (0.34, 0.05, 0.805)
    M["crouch_kick"] = [(0, CR), (1, v1, "io"), (2, v2, "io"), (3, v3_, "in"), (4, vx, "out3"), (5, vo, "lin"),
                        (6, vo2, "lin"), (7, vr, "io"), (8, vr2, "io"), (9, vr3, "io"), (10, CR, "io")]

    # ================================================================ CHUTE NO AR "Mergulho" (8 quadros)
    m1 = dict(TUCK)
    m1.update({"pel": (0.0, 0.0, 0.97), "pr": (12, 12, 0), "ch": (2, 14, 0), "hd": (-2, -24, 0),
               "fr": (0.24, -0.18, 0.66), "kr": (1, -0.1, 0.8), "ftr": (-10, 30, 0),
               "fl": (-0.04, 0.15, 0.56), "kl": (1, 0.15, 0.6),
               "hr": (0.27, -0.22, 1.12), "hl": (0.30, 0.04, 1.20)})
    m2 = dict(m1)
    m2.update({"pel": (0.01, 0.0, 0.965), "pr": (12, -4, 0), "ch": (2, 4, 0), "hd": (-2, -6, 0),
               "fr": (0.40, -0.18, 0.40), "kr": (1, -0.1, 0.5), "ftr": (-10, 0, 0),
               "fl": (0.02, 0.15, 0.62), "kl": (1, 0.15, 0.8),
               "hr": (0.13, -0.24, 1.14), "hl": (0.30, 0.05, 1.22)})
    mx = dict(m2)   # flecha: perna de perto reta em diagonal forte para baixo, tronco para trás
    mx.update({"pel": (0.02, 0.0, 0.96), "pr": (12, -34, 0), "ch": (2, -8, 0), "hd": (0, 30, 0),
               "ftr": (-10, -20, 0), "kr": (0, -0.1, 1),
               "fl": (0.06, 0.15, 0.64), "kl": (1, 0.15, 0.9),
               "hr": (0.0, -0.26, 1.12), "er": (-0.6, -0.6, -0.2),
               "hl": (0.26, 0.06, 1.24), "el": (0.2, 0.6, -0.6)})
    mx = h.kick(mx, "r", 1.0, -1.0, 1.08, lat=-0.18)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, m2, "in"), (3, mx, "out"),
                      (5, add(mx, pr=(0, -1, 0)), "lin"), (7, add(mx, pr=(0, -2, 0)), "lin")]
    return M
