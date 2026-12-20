"""TISNE: boxe limpo e elástico. Fraco = lado da frente (perto, r); forte = lado de trás (longe, l), com o quadril.
Medidas do corpo: braço .532, perna .925, bacia 1.025, ombro 1.525 (Morrowen alisado). Quadros do jogo (15 fps)."""
import math
import ref_poses as R
from posekit import add, mix
E = 1.10      # razão para as poses da Vessra aproveitadas (dano, queda, levantar)

G = dict(R.G)
G.update({"pel": (0.0, 0.0, 0.915), "pr": (13, 7, 0), "ch": (3, 8, 0), "hd": (-3, -13, 0),
          "fr": (0.27, -0.17, 0.090), "ftr": (-13, 0, 0), "kr": (1.0, -0.2, 0.1),
          "fl": (-0.29, 0.16, 0.118), "ftl": (-32, 26, 0), "kl": (1.0, 0.22, -0.05), "tol": 26.0,
          "hr": (0.45, -0.20, 1.38), "er": (-0.1, -0.45, -0.9), "hl": (0.27, 0.05, 1.50), "el": (-0.2, 0.45, -0.9)})
CR = dict(G)
CR.update({"pel": (-0.04, 0.0, 0.50), "pr": (12, 20, 0), "ch": (2, 14, 0), "hd": (-2, -30, 0),
           "fr": (0.30, -0.19, 0.090), "ftr": (-10, 0, 0), "kr": (1.0, -0.25, 0.4),
           "fl": (-0.34, 0.15, 0.125), "ftl": (-25, 48, 0), "kl": (1.0, 0.2, -0.6), "tol": 50.0,
           "hr": (0.44, -0.21, 0.98), "hl": (0.30, 0.05, 1.09)})
TUCK = dict(G)
TUCK.update({"pel": (0.0, 0.0, 1.05), "pr": (12, 18, 0), "ch": (2, 16, 0), "hd": (-2, -28, 0),
             "fr": (0.22, -0.18, 0.60), "ftr": (-10, 35, 0), "kr": (1, -0.15, 0.7),
             "fl": (-0.14, 0.15, 0.52), "ftl": (-10, 50, 0), "kl": (1, 0.15, 0.5), "tol": 0.0,
             "hr": (0.44, -0.22, 1.32), "hl": (0.28, 0.05, 1.46)})
POS = ("pel", "hl", "hr", "fl", "fr")
def esc(P, k): return {c: (tuple(x * k for x in v) if c in POS else v) for c, v in P.items()}
LOOP = {"jump_planar"}
PROPS = {"special": {"evento": {"lancar": 4}}}


def moves(h):
    # poses de dano/queda/levantar/defesa da referência, já partindo da guarda dele
    for alvo, meu in ((R.G, G), (R.CR, CR), (R.TUCK, TUCK)): alvo.clear(); alvo.update(esc(meu, 1 / E))
    ref = R.moves(h)
    M = {n: [(g, esc(P, E), *e) for g, P, *e in ref[n]] for n in ("hit_high", "hit_low", "crouch", "crouch_down", "crouch_block", "knockdown", "getup", "jump")}

    # ---- IDLE: molejo de boxeador, o peso sobe e desce e os punhos respondem atrasados
    a = add(G, pel=(0.015, 0, -0.028), pr=(0, 2, 0), ch=(0, 2, 0), hd=(0, -3, 0), hr=(0.012, 0, -0.012), hl=(0.008, 0, -0.020))
    b = add(G, pel=(-0.010, 0, 0.006), pr=(0, -1, 0), ch=(0, -1, 0), hd=(0, 1, 0), hr=(-0.008, 0, 0.022), hl=(0.0, 0, 0.012))
    M["idle"] = [(0, G), (3.5, a, "io"), (7.5, b, "io"), (11, add(a, pel=(-0.02, 0, 0.004)), "io"), (15, G, "io")]
    M["walk_fwd"] = [(0, G), (15, G)]; M["walk_back"] = [(0, G), (15, G)]

    # ---- JAB (7): braço da frente, ombro entra, volta como elástico
    j1 = add(G, pel=(-0.02, 0, -0.012), pr=(3, 0, 0), ch=(4, 1, 0), hr=(-0.09, 0.0, 0.03))
    j2 = dict(G); j2.update({"pel": (0.075, 0.0, 0.905), "pr": (0, 10, 0), "ch": (-9, 7, 0), "hd": (8, -13, 0), "cvr": (-14, 0, 0),
                             "ftl": (-32, 34, 0), "tol": 34.0, "er": (0.0, -0.3, -1.0), "twr": -40.0, "hl": (0.30, 0.04, 1.49)})
    j2 = h.punch(j2, "r", 1.0, 0.06, 1.12)
    j3 = h.punch(add(j2, pel=(0.012, 0, -0.004), ch=(-1, 1, 0)), "r", 1.0, 0.04, 1.12)
    j4 = mix(j3, G, .5); j4["hr"] = (0.50, -0.21, 1.33)
    M["jab"] = [(0, G), (1, j1, "out"), (2, j2, "out3"), (3, j3, "lin"), (4, j4, "io"), (5, add(G, pel=(0.02, 0, 0), hr=(-0.02, 0, 0.01)), "io"), (6, G, "io")]

    # ---- DIRETO (10): o pé de trás empurra, quadril abre, ombro de trás chega; a mão da frente volta ao queixo
    c1 = add(G, pel=(-0.045, 0, -0.030), pr=(-7, 2, 0), ch=(-8, 3, 0), hd=(8, 0, 0), hl=(-0.06, 0.02, -0.02), hr=(0.02, 0, 0.02))
    c2 = add(G, pel=(0.06, 0, -0.030), pr=(6, 3, 0), ch=(-3, 2, 0), hl=(0.02, 0, 0.0), ftl=(8, 14, 0), tol=14.0)
    c3 = dict(G); c3.update({"pel": (0.155, 0.0, 0.885), "pr": (20, 14, 0), "ch": (4, 9, 0), "hd": (-8, -14, 0), "cvl": (14, 0, 0),
                             "fl": (-0.27, 0.15, 0.150), "ftl": (-14, 48, 0), "tol": 48.0, "kr": (1, -0.2, 0.3),
                             "hr": (0.36, -0.22, 1.43), "er": (-0.2, -0.5, -0.8), "el": (0.0, 0.2, -1.0), "twl": -40.0})
    c3 = h.punch(c3, "l", 1.0, 0.07, 1.12, lat=-0.02)
    c4 = h.punch(add(c3, pel=(0.015, 0, -0.005), ch=(0, 2, 0)), "l", 1.0, 0.04, 1.12, lat=-0.02)
    c6 = mix(c4, G, .45); c6["hl"] = (0.50, 0.02, 1.42)
    M["cross"] = [(0, G), (1, c1, "out"), (2, c2, "in"), (3, c3, "out3"), (4, c4, "lin"), (5, add(c4, pel=(-0.01, 0, 0)), "lin"), (6, c6, "io"),
                  (7, mix(c6, G, .55), "io"), (8, mix(c6, G, .88), "io"), (9, G, "io")]

    # ---- CHUTE (11): perna da frente. Peso vai para trás, joelho sobe, estica na barriga, recolhe pelo mesmo caminho
    f1 = add(G, pel=(-0.06, 0, -0.015), pr=(0, -3, 0), fr=(-0.03, 0, 0.02), ftr=(0, 14, 0)); f1["ftl"] = (-32, 12, 0); f1["tol"] = 12.0; f1["fl"] = (-0.29, 0.16, 0.100)
    f2 = dict(f1); f2.update({"pel": (-0.055, 0.0, 0.935), "pr": (12, -8, 0), "ch": (3, 3, 0), "hd": (-3, 1, 0), "fr": (0.19, -0.16, 0.58), "ftr": (-8, 20, 0),
                              "kr": (1, -0.1, 0.8), "ftl": (-32, 4, 0), "tol": 4.0, "fl": (-0.29, 0.16, 0.092), "kl": (1, 0.2, 0.0), "hr": (0.34, -0.23, 1.39), "hl": (0.21, 0.05, 1.49)})
    f3 = dict(f2); f3.update({"pel": (-0.015, 0.0, 0.945), "pr": (10, -20, 0), "ch": (2, -2, 0), "hd": (-2, 16, 0), "ftr": (-8, -62, 0), "kr": (0, -0.1, 1),
                              "hr": (0.18, -0.27, 1.34), "er": (-0.4, -0.5, -0.7), "hl": (0.15, 0.06, 1.47)})
    f3 = h.kick(f3, "r", 1.0, 0.16, 1.08, lat=-0.15)
    f4 = h.kick(add(f3, pel=(0.012, 0, 0), pr=(0, -1, 0)), "r", 1.0, 0.13, 1.08, lat=-0.15)
    f6 = dict(f2); f6.update({"fr": (0.26, -0.16, 0.55), "pel": (-0.03, 0, 0.935), "pr": (12, -12, 0), "hd": (-3, 6, 0), "ftr": (-8, 0, 0)})
    f7 = mix(f6, G, .5); f7["fr"] = (0.31, -0.17, 0.24); f7["fl"] = (-0.29, 0.16, 0.100)
    f8 = mix(f6, G, .8); f8["fr"] = (0.28, -0.17, 0.092); f8["fl"] = (-0.29, 0.16, 0.112)
    M["kick_front"] = [(0, G), (1, f1, "io"), (2, f2, "io"), (3, f3, "out3"), (4, f4, "lin"), (5, f4, "lin"), (6, f6, "io"), (7, f7, "io"), (8, f8, "io"), (10, G, "io")]

    # ---- CHUTE ALTO (16): circular da perna de trás. Pé de apoio gira no lugar, joelho aponta, canela chicoteia na altura da cabeça
    r1 = add(G, pel=(0.05, 0, -0.035), pr=(-4, 3, 0), ch=(-4, 2, 0), hd=(5, 0, 0), ftl=(6, 16, 0), tol=14.0)
    r2 = dict(G); r2.update({"pel": (0.14, 0.0, 0.925), "pr": (15, 3, 0), "ch": (2, 4, 0), "hd": (-6, -5, 0), "fl": (-0.14, 0.14, 0.36), "ftl": (-20, 62, 0), "tol": 10.0,
                             "kl": (1, 0.2, 0.3), "ftr": (10, 0, 0), "hr": (0.40, -0.24, 1.36), "hl": (0.26, 0.04, 1.49)})
    r3 = dict(r2); r3.update({"pel": (0.17, 0.0, 0.955), "pr": (20, -8, 0), "ch": (2, 1, 0), "hd": (-8, 5, 0), "fl": (0.30, 0.07, 0.82), "ftl": (0, 40, 0), "tol": 0.0,
                              "kl": (0.6, 0.0, 1.0), "ftr": (28, 0, 0), "hr": (0.24, -0.30, 1.22), "er": (-0.4, -0.5, -0.6), "hl": (0.22, 0.05, 1.47)})
    r5 = dict(r3); r5.update({"pel": (0.185, 0.0, 0.975), "pr": (22, -20, 0), "ch": (2, -6, 0), "hd": (-8, 20, 0), "ftl": (0, -28, 0), "kl": (0, 0.0, 1), "ftr": (40, 0, 0),
                              "hr": (-0.02, -0.34, 1.06), "er": (-0.5, -0.5, -0.3), "hl": (0.14, 0.06, 1.46)})
    r5 = h.kick(r5, "l", 0.76, 0.65, 1.08, lat=0.0)
    r4 = mix(r3, r5, .55); r4["fl"] = (0.66, 0.04, 1.22); r4["kl"] = (0.2, 0, 1)
    r6 = h.kick(add(r5, pel=(0.01, 0, 0), pr=(0, -1, 0)), "l", 0.80, 0.60, 1.08, lat=-0.02)
    r8 = dict(r3); r8.update({"fl": (0.42, 0.06, 0.78), "pel": (0.18, 0, 0.95), "pr": (18, -8, 0), "hr": (0.16, -0.30, 1.18)})
    r9 = dict(r2); r9.update({"fl": (0.16, 0.12, 0.42), "pel": (0.16, 0, 0.925), "pr": (15, 2, 0), "ftr": (14, 0, 0), "ftl": (-14, 30, 0), "hr": (0.30, -0.26, 1.28)})
    r10 = mix(r9, G, .4); r10["fl"] = (-0.10, 0.14, 0.24); r10["pel"] = (0.13, 0, 0.905)
    r11 = mix(r9, G, .7); r11["fl"] = (-0.27, 0.16, 0.135); r11["pel"] = (0.07, 0, 0.90); r11["tol"] = 26.0; r11["ftl"] = (-30, 34, 0)
    M["kick_round"] = [(0, G), (1, r1, "out"), (2, r2, "io"), (3, r3, "io"), (4, r4, "in"), (5, r5, "out3"), (6, r6, "lin"), (7, add(r6, pr=(0, 1, 0)), "lin"), (8, r8, "io"),
                       (9, r9, "io"), (10, r10, "lin"), (11, r11, "lin"), (12, mix(r11, G, .5), "io"), (14, G, "io")]

    # ---- DEFESA: guarda fechada, cotovelos juntos, queixo dentro
    bk = dict(G); bk.update({"pel": (-0.04, 0.0, 0.895), "pr": (12, 12, 0), "ch": (2, 12, 0), "hd": (-2, -6, 0), "hr": (0.33, -0.15, 1.54), "er": (0.3, -0.35, -1.0), "twr": 30.0,
                             "hl": (0.28, 0.04, 1.60), "el": (0.3, 0.35, -1.0), "twl": 30.0})
    M["block"] = [(0, mix(G, bk, .55), "out"), (1, mix(G, bk, .9), "out"), (2, bk, "io")]

    # ---- SOCO AGACHADO (8): direto curto da mão da frente, sem levantar
    p1 = add(CR, pel=(-0.015, 0, 0), ch=(3, 0, 0), hr=(-0.08, 0, 0.02))
    p2 = dict(CR); p2.update({"pel": (0.055, 0.0, 0.49), "pr": (2, 18, 0), "ch": (-8, 12, 0), "hd": (6, -28, 0), "cvr": (-12, 0, 0), "er": (0.0, -0.3, -1.0), "twr": -40.0, "hl": (0.32, 0.04, 1.07)})
    p2 = h.punch(p2, "r", 1.0, 0.0, 1.12); p3 = h.punch(add(p2, pel=(0.01, 0, 0)), "r", 1.0, -0.02, 1.12)
    p5 = mix(p3, CR, .5); p5["hr"] = (0.50, -0.22, 0.94)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, p3, "lin"), (4, p5, "io"), (5, mix(p5, CR, .6), "io"), (7, CR, "io")]

    # ---- RASTEIRA (11): senta no calcanhar de trás, mão de longe no chão atrás, perna da frente varre esticada
    s1 = dict(CR); s1.update({"pel": (-0.08, 0.0, 0.46), "pr": (12, 6, 0), "ch": (2, 8, 0), "hd": (-2, -12, 0), "fr": (0.16, -0.19, 0.14), "kr": (0.8, -0.1, 1.0), "ftr": (-10, 10, 0), "kl": (1.0, 0.7, 0.1),
                              "hl": (0.02, 0.20, 0.86), "el": (-0.5, 0.6, -0.4), "hr": (0.36, -0.22, 1.00)})
    s2 = dict(s1); s2.update({"pel": (-0.10, 0.0, 0.40), "kl": (1.0, 0.9, 0.5), "pr": (12, -12, 0), "ch": (2, 4, 0), "hd": (-2, 6, 0), "fr": (0.40, -0.19, 0.17), "ftr": (-10, -14, 0), "kr": (0.4, -0.1, 1.0),
                              "hl": (-0.20, 0.26, 0.60), "hr": (0.28, -0.24, 0.96)})
    s3 = dict(s2); s3.update({"pel": (-0.10, 0.0, 0.36), "pr": (12, -20, 0), "ch": (2, 4, 0), "hd": (-2, 14, 0), "ftr": (-10, -48, 0), "kr": (0, -0.05, 1.0),
                              "hl": (-0.34, 0.28, 0.38), "el": (-0.6, 0.6, 0.2), "fistl": 0.2, "clawl": 1.0, "hr": (0.22, -0.26, 0.94)})
    s3 = h.kick(s3, "r", 1.0, -0.31, 1.08, lat=-0.19); s3["fr"] = (s3["fr"][0], -0.19, max(0.085, s3["fr"][2]))
    s4 = add(s3, pel=(0.015, 0, 0), fr=(0.012, 0, 0.0))
    s6 = dict(s2); s6.update({"fr": (0.46, -0.19, 0.14)})
    s7 = mix(s1, CR, .45); s7["fr"] = (0.30, -0.19, 0.10)
    M["crouch_kick"] = [(0, CR), (1, s1, "io"), (2, s2, "io"), (3, mix(s2, s3, .55), "in"), (4, s3, "out3"), (5, s4, "lin"), (6, s4, "lin"), (7, s6, "io"), (8, s7, "io"), (10, CR, "io")]

    # ---- CHUTE NO AR (8): corpo estica numa diagonal, perna de perto desce reta, joelho de longe recolhido
    k1 = dict(TUCK); k1.update({"pr": (12, 8, 0), "ch": (2, 8, 0), "hd": (-2, -14, 0), "fr": (0.28, -0.17, 0.76), "kr": (1, -0.1, 0.9), "hr": (0.34, -0.25, 1.28)})
    k2 = dict(k1); k2.update({"pel": (0.02, 0.0, 1.05), "pr": (12, -18, 0), "ch": (2, -4, 0), "hd": (-2, 12, 0), "ftr": (-10, -25, 0), "kr": (0, -0.1, 1),
                              "fl": (-0.02, 0.15, 0.62), "kl": (1, 0.15, 0.7), "hr": (0.02, -0.32, 1.22), "er": (-0.6, -0.5, -0.3), "hl": (0.24, 0.06, 1.46)})
    k2 = h.kick(k2, "r", 1.0, -0.50, 1.08, lat=-0.18)
    M["jump_kick"] = [(0, TUCK), (1, k1, "io"), (2, mix(k1, k2, .65), "in"), (3, k2, "out"), (5, add(k2, pr=(0, -1, 0)), "lin"), (7, add(k2, pr=(0, -2, 0)), "lin")]

    # ---- SOCO NO AR (7): corpo alongado, direto da mão de trás para baixo, pernas para trás
    q1 = dict(TUCK); q1.update({"pr": (4, 8, 0), "ch": (-4, 8, 0), "hd": (2, -16, 0), "hl": (0.16, 0.10, 1.52), "hr": (0.46, -0.22, 1.30)})
    q2 = dict(TUCK); q2.update({"pel": (0.03, 0.0, 1.05), "pr": (18, 24, 0), "ch": (4, 12, 0), "hd": (-8, -32, 0), "cvl": (14, 0, 0), "fr": (0.06, -0.18, 0.50), "kr": (1, -0.15, 0.3),
                                "fl": (-0.46, 0.15, 0.46), "kl": (1, 0.15, -0.2), "ftl": (-10, 70, 0), "el": (0.0, 0.2, -1.0), "twl": -40.0, "hr": (0.20, -0.30, 1.22), "er": (-0.5, -0.5, -0.4)})
    q2 = h.punch(q2, "l", 1.0, -0.34, 1.12, lat=-0.02)
    M["jump_punch"] = [(0, TUCK), (1, q1, "out"), (2, q2, "out3"), (4, add(q2, pr=(0, 1, 0)), "lin"), (6, add(q2, pr=(0, 2, 0)), "lin")]

    # ---- PLANAR (laço de 10): peito aberto, braços para trás e para fora, pernas soltas como cauda; ondula
    w0 = dict(G); w0.update({"pel": (0.0, 0.0, 1.08), "pr": (16, 20, 0), "ch": (4, -8, 0), "hd": (-6, -16, 0),
                             "fr": (-0.05, -0.17, 0.42), "kr": (1, -0.1, 0.1), "ftr": (-10, 62, 0), "fl": (-0.42, 0.15, 0.40), "kl": (1, 0.1, -0.2), "ftl": (-12, 78, 0), "tol": 0.0,
                             "hr": (-0.42, -0.36, 1.40), "er": (-0.2, -0.5, 0.6), "hl": (0.50, 0.28, 1.72), "el": (0.0, 0.5, -0.8), "fistl": 0.1, "fistr": 0.1, "clawl": 1.0, "clawr": 1.0})
    w1 = add(w0, pel=(0, 0, 0.018), pr=(0, -3, 0), ch=(0, -2, 0), hr=(0.02, -0.01, -0.09), hl=(0.0, 0.01, -0.09), fr=(0.05, 0, -0.02), fl=(0.06, 0, 0.03))
    M["jump_planar"] = [(0, w0), (5, w1, "io"), (10, w0, "io")]

    # ---- RAJADA (20): recolhe os dois punhos no flanco, peito acende, e solta quatro socos de pistão: r, l, r, l
    e1 = dict(G); e1.update({"pel": (-0.06, 0.0, 0.875), "pr": (6, 8, 0), "ch": (-6, 10, 0), "hd": (8, -16, 0), "hr": (0.10, -0.28, 1.12), "er": (-0.9, -0.3, -0.2),
                             "hl": (0.18, 0.02, 1.16), "el": (-0.8, 0.4, -0.3), "kr": (1, -0.2, 0.2)})
    e2 = add(e1, pel=(-0.02, 0, -0.012), hr=(-0.05, 0, 0.0), hl=(-0.04, 0, 0.0))
    def soco(s, pel, sob, outra):
        P = dict(G); P.update({"pel": pel, "pr": (2, 12, 0) if s == "r" else (20, 13, 0), "ch": (-8, 7, 0) if s == "r" else (3, 8, 0), "hd": (6, -15, 0) if s == "r" else (-8, -15, 0),
                               "ftl": (-24, 40, 0), "tol": 40.0, "fl": (-0.28, 0.16, 0.138), "kr": (1, -0.2, 0.3), "e" + s: (0.0, -0.3 if s == "r" else 0.2, -1.0), "tw" + s: -40.0, "cv" + s: (-12 if s == "r" else 12, 0, 0)})
        P["hl" if s == "r" else "hr"] = outra; P["el" if s == "r" else "er"] = (-0.8, 0.4 if s == "r" else -0.4, -0.5)
        return h.punch(P, s, 1.0, sob, 1.12, lat=None if s == "r" else -0.02)
    a1 = soco("r", (0.07, 0, 0.885), 0.04, (0.20, 0.08, 1.34)); a2 = soco("l", (0.10, 0, 0.880), 0.02, (0.20, -0.26, 1.28))
    a3 = soco("r", (0.12, 0, 0.880), 0.02, (0.20, 0.08, 1.34)); a4 = soco("l", (0.165, 0, 0.870), 0.04, (0.12, -0.28, 1.24))
    M["special"] = [(0, G), (1, mix(G, e1, .7), "out"), (2, e1, "io"), (3, e2, "io"), (4, a1, "out3"), (5, mix(a1, a2, .5), "lin"), (6, a2, "out3"), (7, mix(a2, a3, .5), "lin"),
                    (8, a3, "out3"), (9, mix(a3, a4, .4), "lin"), (10, a4, "out3"), (12, add(a4, pel=(0.012, 0, -0.004)), "lin"), (14, mix(a4, G, .4), "io"), (16, mix(a4, G, .8), "io"), (18, G, "io")]

    # ---- ECLIPSE (18): recolhe-se em volta do peito (0-6), estoura aberto (7-8) | some no jogo | refaz-se encolhido e levanta (9-17)
    o1 = dict(G); o1.update({"pel": (-0.02, 0.0, 0.80), "pr": (12, 20, 0), "ch": (2, 26, 0), "hd": (-2, 4, 0), "hr": (0.30, -0.14, 1.12), "er": (0.2, -0.8, -0.4), "hl": (0.28, 0.02, 1.18), "el": (0.2, 0.8, -0.4)})
    o2 = dict(CR); o2.update({"pel": (-0.02, 0.0, 0.60), "pr": (12, 28, 0), "ch": (2, 34, 0), "hd": (-2, 16, 0), "hr": (0.36, -0.12, 0.84), "er": (0.2, -0.8, -0.3), "hl": (0.34, 0.02, 0.90), "el": (0.2, 0.8, -0.3),
                              "fl": (-0.28, 0.16, 0.125), "fr": (0.25, -0.18, 0.09)})
    o3 = add(o2, pel=(0, 0, -0.02), ch=(0, 4, 0), hd=(0, 4, 0))
    ox = dict(G); ox.update({"pel": (0.0, 0.0, 0.95), "pr": (14, -6, 0), "ch": (6, -18, 0), "hd": (-4, 6, 0), "fr": (0.34, -0.18, 0.09), "fl": (-0.34, 0.16, 0.12),
                             "hr": (-0.66, -0.30, 1.52), "er": (-0.2, -0.5, -0.5), "hl": (0.40, 0.42, 1.72), "el": (0.2, 0.5, -0.5), "fistl": 0.0, "fistr": 0.0, "clawl": 1.0, "clawr": 1.0})
    M["eclipse"] = [(0, G), (1, mix(G, o1, .6), "io"), (2, o1, "io"), (3, mix(o1, o2, .6), "io"), (4, o2, "out"), (5, o3, "io"), (6, add(o3, pel=(0, 0, -0.01)), "io"), (7, mix(o3, ox, .8), "lin"),
                    (8, ox, "out"), (9, o3, "lin"), (11, mix(o2, o1, .5), "io"), (13, o1, "io"), (15, mix(o1, G, .65), "io"), (17, G, "io")]

    # ---- ENTRADA (20): junta-se do chão, abre o peito para o eclipse acender e sobe a guarda
    i1 = dict(G); i1.update({"pel": (0.0, 0.0, 1.0), "pr": (14, -2, 0), "ch": (6, -10, 0), "hd": (-4, 2, 0), "fr": (0.14, -0.16, 0.09), "fl": (-0.14, 0.15, 0.092), "ftl": (-24, 4, 0), "tol": 4.0,
                             "hr": (-0.06, -0.40, 0.98), "er": (-0.6, -0.5, 0.0), "hl": (0.12, 0.42, 1.02), "el": (-0.4, 0.6, 0.0), "fistl": 0.2, "fistr": 0.2, "clawl": .8, "clawr": .8})
    M["intro"] = [(0, o3), (4, o2, "io"), (9, i1, "io"), (12, add(i1, ch=(0, -3, 0), hr=(0, -.02, .03), hl=(0, .02, .03)), "io"), (15, mix(i1, G, .6), "io"), (17, G, "io"), (19, G, "lin")]
    # ---- VITÓRIA (26): endireita, solta os braços, olha para o alto e ergue o punho de trás fechado (o sol na mão)
    v2 = dict(i1); v2.update({"pr": (16, -2, 0), "ch": (6, -8, 0), "hd": (-6, -14, 0), "hl": (0.20, 0.16, 2.02), "el": (0.5, 0.5, -0.3), "fistl": 1.0, "clawl": 0.0, "hr": (0.02, -0.30, 1.04), "er": (-0.5, -0.6, -0.1), "fistr": 1.0, "clawr": 0.0})
    v1 = mix(i1, v2, .5); v1["hl"] = (0.34, 0.20, 1.50)
    M["victory"] = [(0, G), (4, i1, "io"), (7, i1, "io"), (9, v1, "io"), (12, v2, "out"), (18, add(v2, ch=(0, -2, 0), hl=(0, 0, .02)), "io"), (25, v2, "io")]
    return M


def _andar(back):
    """passo de boxeador: o pé que vai primeiro é o do lado da direção; guarda quase parada, corpo em mola"""
    A, LIFT, DUTY = (0.10, 0.05, 0.60) if back else (0.13, 0.065, 0.58)
    B = add(G, pel=(-0.02, 0, -0.005), pr=(0, -3, 0), ch=(0, -2, 0), hd=(0, 3, 0)) if back else add(G, pel=(0.025, 0, -0.018), pr=(0, 3, 0), ch=(0, 2, 0), hd=(0, -4, 0))
    def pe(p):
        if p < DUTY: return 1 - 2 * p / DUTY, 0.0, 0.0
        q = (p - DUTY) / (1 - DUTY); return -1 + 2 * q * q * (3 - 2 * q), LIFT * math.sin(math.pi * q), q
    def ex(f, P):
        ph = (f - 1) / 30.0 * (-1 if back else 1) + DUTY / 2; P = dict(B)
        for c, o, ft in (("fr", 0.0, "ftr"), ("fl", 0.5, "ftl")):
            s, up, q = pe((ph + o) % 1.0); x, l, u = G[c]; P[c] = (x + A * s, l, u + up)
            if up > 0: P[ft] = (G[ft][0], G[ft][1] + 18 * math.sin(math.pi * q), 0)
        bob = math.cos(4 * math.pi * ph); sw = math.sin(2 * math.pi * ph)
        x, l, u = B["pel"]; P["pel"] = (x, l, u - 0.016 * (1 + bob) / 2)
        P["pr"] = (B["pr"][0] + 3 * sw, B["pr"][1], 0); P["ch"] = (B["ch"][0] - 3 * sw, B["ch"][1], 0)
        x, l, u = B["hr"]; P["hr"] = (x + .018 * sw, l, u - .014 * bob); x, l, u = B["hl"]; P["hl"] = (x - .012 * sw, l, u - .012 * bob)
        return P
    return ex
EXTRA = {"walk_fwd": _andar(False), "walk_back": _andar(True)}


def depois(arm, feitas):
    """deitado, as línguas das costas e as manchas soltas se recolhem: senão elas tocam o chão e o corpo fica no ar"""
    import bpy
    for nome in feitas:
        act = bpy.data.actions[nome]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
        tempo = {"knockdown": ((1, 1.0), (7, .7), (15, .12), (31, .12)), "getup": ((1, .12), (6, .12), (15, 1.0))}.get(nome, ((1, 1.0),))
        for b in ("bruma_costas", "bruma_l", "bruma_r"):
            pb = arm.pose.bones[b]
            for f, e in tempo: pb.scale = (e, e, e); pb.keyframe_insert("scale", frame=f, group=b)
            pb.scale = (1, 1, 1)
