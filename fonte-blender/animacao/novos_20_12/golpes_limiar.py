"""LIMIAR, a porta dourada: estilo PESADO e solene. Um ídolo que anda: tronco reto, queixo alto, uma palma aberta à
frente (a "porta") e o outro punho guardado no peito. Nada de brutamontes curvado: ele não se joga no golpe, ele
desloca o corpo inteiro, chega no lugar e PARA. Golpes: palma, antebraço de cima para baixo, joelho, sola.
Espaço do personagem (posekit): f frente, l lado longe (+), u cima. r = lado perto da câmera. Quadros a 15 fps.
Corpo (Morrowen): coxa .523 canela .402, braço .275 + .257, ombro a .50 da bacia."""
import math
from mathutils import Vector
from posekit import add, mix, W, map_frames, unrot

LOOP = {"limiar_queda"}
PROPS = {"special": {"evento": {"lancar": 5}}, "limiar_queda": {"chao": "livre"}, "getup": {"chao": "livre"}}
ANK = 0.088

G = {
    "pel": (0.0, 0.0, 0.965), "pr": (12, 0, 0), "ch": (2, -2, 0), "hd": (-4, 2, 0),
    "fr": (0.25, -0.16, ANK), "ftr": (-12, 0, 0), "kr": (1.0, -0.18, 0.0), "tor": 0.0,
    "fl": (-0.24, 0.14, ANK), "ftl": (-30, 0, 0), "kl": (1.0, 0.25, 0.0), "tol": 0.0,
    "hr": (0.40, -0.17, 1.25), "er": (-0.1, -0.35, -1.0),
    "hl": (0.23, 0.03, 1.12), "el": (-0.5, 0.7, -0.4),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
    "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 0.0, "clawl": 0.0, "clawr": 0.0,
}


def moves(h):
    rig = h.rig; H0 = rig.H0

    def mao(P, s, dedos, palma):
        """aponta os dedos e a palma da mão s (no espaço do personagem), dobrando só o punho"""
        P = dict(P); P["w" + s] = (0, 0, 0); rig.solve(P)
        fg = (H0["middle_01_" + s] - H0["hand_" + s]).normalized()
        a = H0["index_01_" + s] - H0["pinky_01_" + s]
        n = fg.cross(a) if s == "r" else a.cross(fg)      # palma no repouso
        q = map_frames(fg, n.normalized(), W(dedos).normalized(), W(palma).normalized())
        P["w" + s] = tuple(round(x, 1) for x in unrot(rig.D["lowerarm_" + s].inverted() @ q))
        return P

    def porta(P): return mao(P, "r", (0.35, 0, 1), (1, -0.15, -0.35))     # palma aberta à frente, dedos para cima
    def com(P, **k): Q = dict(P); Q.update(k); return Q

    g = porta(G)
    CR = com(G, pel=(-0.04, 0.0, 0.57), pr=(12, 8, 0), ch=(2, 6, 0), hd=(-4, -10, 0),
             fr=(0.26, -0.18, ANK), ftr=(-12, 0, 0), kr=(1.0, -0.25, 0.4),
             fl=(-0.33, 0.15, 0.12), ftl=(-25, 45, 0), tol=45.0, kl=(1.0, 0.2, -0.7),
             hr=(0.40, -0.20, 0.90), hl=(0.22, 0.04, 0.76))
    CR = porta(CR)
    M = {}

    # ================================================================ PARADO (24): respiração lenta de estátua
    i1 = porta(add(G, pel=(0.004, 0, -0.012), ch=(0, 1.5, 0), hd=(0, -1, 0), hr=(0.006, 0, -0.018), hl=(0, 0, -0.016)))
    i2 = porta(add(G, pel=(-0.004, 0, 0.004), ch=(0, -2.5, 0), hd=(0, 2, 0), hr=(0, 0, 0.012), hl=(0.004, 0, 0.012)))
    M["idle"] = [(0, g), (7, i1, "io"), (17, i2, "io"), (24, g, "io")]
    M["walk_fwd"] = [(0, g), (18, g, "lin")]
    M["walk_back"] = [(0, g), (18, g, "lin")]

    # ================================================================ PALMA (10): a palma da porta empurra reto
    j1 = porta(com(add(G, pel=(-0.03, 0, -0.015), pr=(4, -2, 0), ch=(6, -2, 0)), hr=(0.20, -0.22, 1.30), er=(-0.8, -0.5, -0.5)))
    j2 = com(G, pel=(0.10, 0, 0.945), pr=(0, 5, 0), ch=(-10, 4, 0), hd=(10, -6, 0), fr=(0.33, -0.16, ANK),
             er=(0.0, -0.4, -1.0), hl=(0.22, 0.03, 1.10), cvr=(0, 0, 0))
    j2 = h.punch(j2, "r", 1.0, 0.0, 1.06, lat=-0.16)
    jp = lambda P: mao(P, "r", (0.12, 0.0, 1), (1, 0, -0.1))
    j2 = jp(j2)
    jm = mix(j1, j2, 0.45); jm["fr"] = (0.30, -0.16, 0.12); jm["pel"] = (0.04, 0, 0.955)
    j3 = jp(h.punch(add(j2, pel=(0.012, 0, -0.004)), "r", 1.0, -0.01, 1.06, lat=-0.16))
    M["jab"] = [(0, g), (1, j1, "out"), (2, jm, "in"), (3, j2, "out3"), (4, j3, "lin"), (5, j3, "lin"),
                (6, mix(j3, g, 0.30), "io"), (7, mix(j3, g, 0.62), "io"), (8, mix(j3, g, 0.88), "io"), (9, g, "io")]

    # ================================================================ ANTEBRAÇO (15): o braço de longe sobe ao
    # céu, o pé da frente dá o passo e o antebraço desce como uma laje; trava no fim
    c1 = porta(com(G, pel=(-0.05, 0, 0.965), pr=(8, -4, 0), ch=(-2, -8, 0), hd=(0, 8, 0),
                   hr=(0.44, -0.16, 1.32), hl=(0.04, 0.22, 1.52), el=(-0.7, 0.7, -0.2)))
    c2 = porta(com(c1, pel=(-0.06, 0, 0.975), pr=(6, -6, 0), ch=(-4, -10, 0), hr=(0.46, -0.16, 1.34),
                   hl=(0.00, 0.20, 1.88), el=(0.2, 0.8, -0.1)))
    c3 = com(c2, pel=(0.06, 0, 0.965), pr=(12, 0, 0), ch=(2, -6, 0), hd=(-2, 4, 0), fr=(0.42, -0.16, 0.17), ftr=(-12, -10, 0),
             hr=(0.38, -0.18, 1.28), hl=(0.20, 0.14, 1.97), el=(0.6, 0.7, 0.1), tol=10.0, ftl=(-28, 10, 0))
    cx = com(G, pel=(0.23, 0, 0.895), pr=(18, 12, 0), ch=(6, 10, 0), hd=(-8, -12, 0), fr=(0.54, -0.16, ANK), kr=(1, -0.18, 0.15),
             fl=(-0.24, 0.14, 0.115), ftl=(-24, 30, 0), tol=30.0, hr=(0.40, -0.24, 1.06), er=(-0.5, -0.6, -0.6),
             el=(0.0, 0.5, 0.8), fistr=1.0)
    cm = com(mix(c3, cx, 0.55), hl=(0.58, 0.10, 1.78), el=(0.6, 0.6, 0.5), fr=(0.52, -0.16, 0.11))
    cx = h.punch(cx, "l", 1.0, -0.10, 1.06, lat=0.02)
    cy = h.punch(add(cx, pel=(0.01, 0, -0.012), ch=(0, 1.5, 0)), "l", 1.0, -0.14, 1.06, lat=0.02)
    cr1 = com(mix(cy, g, 0.30), fr=(0.50, -0.16, ANK), hl=(0.52, 0.05, 1.16))
    cr2 = com(mix(cy, g, 0.60), fr=(0.40, -0.16, 0.125))
    cr3 = com(mix(cy, g, 0.85), fr=(0.29, -0.16, 0.10))
    M["cross"] = [(0, g), (1, c1, "io"), (2, c2, "out"), (3, c3, "io"), (4, cm, "in"), (5, cx, "out"), (6, cy, "lin"),
                  (7, cy, "lin"), (8, cy, "lin"), (9, cr1, "io"), (11, cr2, "io"), (13, cr3, "io"), (14, g, "io")]

    # ================================================================ JOELHO (13): passo do pé de trás que vira
    # joelhada na barriga; o pé de apoio (perto) não sai do lugar
    k1 = porta(com(G, pel=(0.07, 0, 0.945), pr=(8, 4, 0), ch=(2, 2, 0), hd=(-4, -4, 0), fl=(-0.20, 0.14, 0.14), ftl=(-24, 35, 0), tol=20.0,
                   hr=(0.46, -0.18, 1.34)))
    k2 = porta(com(G, pel=(0.17, 0, 0.965), pr=(10, 2, 0), ch=(2, 2, 0), hd=(-4, -2, 0), fl=(0.06, 0.12, 0.34), ftl=(-14, 45, 0),
                   kl=(1.0, 0.1, 0.3), hr=(0.48, -0.18, 1.40), hl=(0.24, 0.05, 1.18)))
    kx = porta(com(G, pel=(0.27, 0, 1.000), pr=(14, -14, 0), ch=(2, -2, 0), hd=(-2, 12, 0),
                   fl=(0.52, 0.06, 0.70), ftl=(-8, 40, 0), kl=(0.5, 0.0, 1.0), kr=(1, -0.15, 0.0),
                   hr=(0.42, -0.24, 1.50), hl=(0.26, 0.06, 1.24)))
    kx["fr"] = (0.25, -0.16, ANK)
    ky = add(kx, pel=(0.012, 0, 0.0), pr=(0, -1, 0), fl=(0.008, 0, 0.0))
    kb = porta(com(k2, fl=(0.16, 0.12, 0.40), pel=(0.19, 0, 0.965), pr=(10, -2, 0)))
    kc = porta(com(G, pel=(0.10, 0, 0.955), pr=(11, 1, 0), fl=(-0.07, 0.13, 0.17), ftl=(-24, 20, 0), hr=(0.44, -0.17, 1.30)))
    M["kick_front"] = [(0, g), (1, k1, "io"), (2, k1, "lin"), (3, k2, "in"), (4, kx, "out3"), (5, ky, "lin"), (6, ky, "lin"),
                       (7, kb, "io"), (8, kc, "io"), (9, com(mix(kc, g, 0.5), fl=(-0.19, 0.14, 0.105)), "io"),
                       (10, com(mix(kc, g, 0.75), fl=(-0.24, 0.14, ANK)), "lin"), (12, g, "io")]

    # ================================================================ SOLA (20): junta os pés, ergue o joelho de
    # perto, espera um instante lá em cima e empurra a sola na altura do peito; o pé desce pisando
    s1 = porta(com(G, pel=(0.04, 0, 0.955), pr=(12, 2, 0), fl=(-0.14, 0.14, 0.13), ftl=(-26, 15, 0), tol=10.0))
    s2 = porta(com(G, pel=(0.11, 0, 0.970), fl=(0.06, 0.13, ANK), ftl=(-26, 0, 0), kl=(1.0, 0.2, 0.0), hr=(0.42, -0.18, 1.28)))
    s3 = porta(com(s2, pel=(0.08, 0, 0.990), pr=(12, -2, 0), fr=(0.30, -0.16, 0.34), ftr=(-12, 10, 0), kr=(1, -0.12, 0.5)))
    s4 = porta(com(s3, pel=(0.05, 0, 1.000), pr=(12, -10, 0), ch=(2, -4, 0), hd=(-2, 10, 0), fr=(0.36, -0.15, 0.86), ftr=(-8, -45, 0),
                   kr=(0.6, -0.1, 1.0), hr=(0.36, -0.24, 1.42), hl=(0.14, 0.06, 1.16)))
    s4b = porta(add(s4, pel=(-0.012, 0, 0.0), pr=(0, -1, 0), fr=(-0.03, 0, 0.03)))
    sx = com(s4, pel=(0.13, 0, 0.995), pr=(14, -22, 0), ch=(2, -2, 0), hd=(0, 20, 0), ftr=(-6, -68, 0), kr=(0, -0.1, 1),
             hr=(0.18, -0.30, 1.30), er=(-0.5, -0.6, -0.6), hl=(0.06, 0.08, 1.16), fistr=0.0)
    sx = h.kick(sx, "r", 1.0, 0.40, 1.06, lat=-0.15)
    sy = h.kick(add(sx, pel=(0.012, 0, 0), pr=(0, -1, 0)), "r", 1.0, 0.39, 1.06, lat=-0.15)
    s7 = com(s4, pel=(0.14, 0, 0.985), pr=(12, -8, 0), fr=(0.50, -0.16, 0.66), ftr=(-10, -20, 0), kr=(0.8, -0.1, 0.9), hr=(0.32, -0.24, 1.32))
    s8 = porta(com(G, pel=(0.20, 0, 0.925), pr=(12, 4, 0), ch=(2, 4, 0), hd=(-4, -4, 0), fr=(0.48, -0.16, 0.16), ftr=(-12, -8, 0), kr=(1, -0.18, 0.3),
                   fl=(0.06, 0.13, 0.10), ftl=(-26, 8, 0), tol=8.0, hr=(0.46, -0.18, 1.20)))
    s9 = porta(com(s8, pel=(0.22, 0, 0.875), pr=(12, 8, 0), ch=(2, 6, 0), hd=(-4, -8, 0), fr=(0.48, -0.16, ANK), ftr=(-12, 0, 0), hr=(0.50, -0.18, 1.10), hl=(0.36, 0.03, 0.99)))
    s10 = com(s9, pel=(0.18, 0, 0.91), fl=(-0.02, 0.14, 0.14), ftl=(-28, 15, 0), tol=12.0)
    s11 = com(mix(s9, g, 0.55), pel=(0.11, 0, 0.94), fr=(0.40, -0.16, ANK), fl=(-0.14, 0.14, ANK))
    s12 = com(mix(s9, g, 0.85), pel=(0.05, 0, 0.955), fr=(0.32, -0.16, 0.11), fl=(-0.19, 0.14, ANK))
    M["kick_round"] = [(0, g), (1, s1, "io"), (2, s2, "io"), (3, s3, "io"), (4, s4, "out"), (5, s4b, "lin"), (6, sx, "out3"),
                       (7, sy, "lin"), (8, sy, "lin"), (9, sy, "lin"), (10, s7, "io"), (11, s8, "io"), (12, s9, "in"), (13, s9, "lin"),
                       (14, s10, "io"), (15, s11, "io"), (17, s12, "io"), (19, g, "io")]

    # ================================================================ DANO: ele não chacoalha, ele inclina inteiro
    hh = com(G, pel=(-0.07, 0, 0.955), pr=(12, -8, 0), ch=(4, -14, 0), hd=(4, -16, 0), hr=(0.20, -0.30, 1.16), er=(-0.4, -0.6, -0.7),
             hl=(0.08, 0.10, 1.18), clawr=0.4, fr=(0.25, -0.16, ANK))
    M["hit_high"] = [(0, g), (1, mix(g, hh, 0.55), "lin"), (2, hh, "out"), (3, mix(hh, g, 0.25), "io"), (4, mix(hh, g, 0.55), "io"),
                     (5, mix(hh, g, 0.82), "io"), (6, g, "io")]
    hb = com(G, pel=(-0.10, 0, 0.90), pr=(12, 18, 0), ch=(2, 22, 0), hd=(0, 4, 0), hr=(0.30, -0.20, 0.98), er=(-0.4, -0.6, -0.6),
             hl=(0.24, 0.04, 1.00), clawr=0.5)
    M["hit_low"] = [(0, g), (1, mix(g, hb, 0.4), "lin"), (2, mix(g, hb, 0.8), "lin"), (3, hb, "out"), (4, mix(hb, g, 0.4), "io"),
                    (5, mix(hb, g, 0.75), "io"), (6, g, "io")]

    # ================================================================ DEFESA: o antebraço de perto vira coluna na
    # frente do rosto, o punho de longe apoia por trás
    bk = com(G, pel=(-0.04, 0, 0.94), pr=(12, 4, 0), ch=(2, 4, 0), hd=(-4, -6, 0), fistr=1.0,
             hr=(0.36, -0.12, 1.56), er=(0.5, -0.25, -1.0), hl=(0.33, 0.02, 1.36), el=(0.2, 0.5, -1.0))
    M["block"] = [(0, mix(g, bk, 0.55), "out"), (1, mix(g, bk, 0.9), "out"), (2, bk, "io")]
    cbk = com(CR, pel=(-0.06, 0, 0.555), ch=(2, 10, 0), hd=(-4, -14, 0), fistr=1.0, wr=(0, 0, 0),
              hr=(0.38, -0.14, 1.14), er=(0.5, -0.25, -1.0), hl=(0.33, 0.02, 0.96), el=(0.2, 0.5, -1.0))
    M["crouch_block"] = [(0, mix(CR, cbk, 0.55), "out"), (1, mix(CR, cbk, 0.9), "out"), (2, cbk, "io")]

    # ================================================================ AGACHADO: joelho no chão, tronco ainda reto
    M["crouch"] = [(0, CR), (10, porta(add(CR, pel=(0, 0, -0.012), ch=(0, 1.5, 0), hr=(0, 0, -0.012), hl=(0, 0, -0.01))), "io"), (20, CR, "io")]
    M["crouch_down"] = [(0, mix(g, CR, 0.32)), (1, mix(g, CR, 0.70), "lin"), (2, CR, "out")]
    p1 = porta(com(add(CR, pel=(-0.02, 0, 0.0), ch=(5, -2, 0)), hr=(0.20, -0.25, 0.94), er=(-0.8, -0.5, -0.4)))
    p2 = com(CR, pel=(0.06, 0, 0.56), pr=(2, 12, 0), ch=(-8, 6, 0), hd=(8, -14, 0), er=(0, -0.4, -1.0), hl=(0.26, 0.03, 0.78))
    p2 = jp(h.punch(p2, "r", 1.0, -0.06, 1.06, lat=-0.17)); p3 = jp(h.punch(add(p2, pel=(0.01, 0, 0)), "r", 1.0, -0.07, 1.06, lat=-0.17))
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, p3, "lin"), (4, p3, "lin"), (5, mix(p3, CR, 0.35), "io"),
                         (6, mix(p3, CR, 0.7), "io"), (7, mix(p3, CR, 0.92), "io"), (8, CR, "io")]
    # rasteira: senta no calcanhar de trás, o tronco fica de pé e a perna da frente corre esticada rente ao chão
    r1 = porta(com(CR, pel=(-0.07, 0, 0.53), pr=(12, 6, 0), ch=(2, 6, 0), hd=(-4, -8, 0), fr=(0.15, -0.18, 0.12), ftr=(-10, 12, 0), kr=(0.7, -0.1, 1.0),
                   hr=(0.36, -0.24, 0.94)))
    r2 = porta(com(r1, pel=(-0.07, 0, 0.50), fr=(0.40, -0.18, 0.12), ftr=(-10, 0, 0), kr=(0.4, -0.06, 1.0), hr=(0.33, -0.26, 0.96)))
    rx = com(r2, pel=(0.0, 0, 0.475), pr=(12, 2, 0), ch=(2, 6, 0), hd=(-4, -4, 0), ftr=(-8, -35, 0), kr=(0, -0.05, 1.0),
             hr=(0.30, -0.28, 0.98), hl=(0.20, 0.06, 0.74))
    rx = h.kick(rx, "r", 1.0, -0.40, 1.06, lat=-0.18); f = rx["fr"]; rx["fr"] = (f[0], f[1], max(0.10, f[2])); rx = porta(rx)
    ry = add(rx, fr=(-0.02, 0, 0))
    M["crouch_kick"] = [(0, CR), (1, r1, "io"), (2, r1, "lin"), (3, r2, "in"), (4, rx, "out3"), (5, ry, "lin"), (6, ry, "lin"), (7, ry, "lin"),
                        (8, com(r2, fr=(0.46, -0.18, 0.12)), "io"), (9, com(r1, fr=(0.28, -0.18, 0.12), pel=(-0.06, 0, 0.55)), "io"),
                        (10, mix(r1, CR, 0.75), "io"), (11, CR, "io")]

    # ================================================================ PULO: sobe reto, quase levitando; um joelho sobe
    up = com(G, pel=(0, 0, 1.09), pr=(12, 0, 0), ch=(2, -4, 0), hd=(-2, 6, 0), fr=(0.08, -0.15, 0.16), ftr=(-12, 50, 0), kr=(1, -0.1, 0),
             fl=(-0.10, 0.13, 0.18), ftl=(-14, 55, 0), kl=(1, 0.1, 0), hr=(0.22, -0.34, 1.02), er=(-0.5, -0.8, 0.0), hl=(0.08, 0.30, 1.08), el=(-0.6, 0.8, 0.0))
    tk = com(up, pel=(0, 0, 1.10), pr=(12, 6, 0), ch=(2, 4, 0), hd=(-2, -6, 0), fr=(0.22, -0.16, 0.58), ftr=(-10, 35, 0), kr=(1, -0.12, 0.7),
             fl=(-0.14, 0.14, 0.40), ftl=(-12, 55, 0), kl=(1, 0.12, 0.2), hr=(0.36, -0.24, 1.28), er=(-0.4, -0.7, -0.4), hl=(0.20, 0.14, 1.26), el=(-0.5, 0.7, -0.4))
    ld = com(up, pel=(0, 0, 1.04), pr=(12, 4, 0), ch=(2, 2, 0), hd=(-2, -4, 0), fr=(0.22, -0.16, 0.16), ftr=(-12, 10, 0), kr=(1, -0.15, 0.2),
             fl=(-0.18, 0.14, 0.20), ftl=(-20, 25, 0), hr=(0.40, -0.18, 1.32), er=(-0.2, -0.5, -0.8), hl=(0.22, 0.06, 1.20), el=(-0.5, 0.7, -0.4))
    M["jump"] = [(0, up), (2, mix(up, tk, 0.35), "lin"), (4, mix(up, tk, 0.8), "lin"), (6, tk, "out"), (9, add(tk, fr=(0, 0, 0.02)), "io"),
                 (12, mix(tk, ld, 0.7), "io"), (14, ld, "out")]
    # pisão no ar: a sola de perto desce reta, o tronco em pé
    q1 = com(tk, fr=(0.22, -0.16, 0.80), ftr=(-8, -5, 0), kr=(0.8, -0.1, 1.0), pr=(12, -2, 0), hd=(-2, 0, 0))
    qx = com(tk, pel=(0.02, 0, 1.10), pr=(12, -12, 0), ch=(2, 0, 0), hd=(-2, 8, 0), ftr=(-8, -30, 0), kr=(0.3, -0.1, 1), fl=(-0.06, 0.14, 0.60), kl=(1, 0.12, 0.6),
             hr=(0.16, -0.36, 1.26), hl=(0.20, 0.14, 1.30))
    qx = h.kick(qx, "r", 1.0, -0.95, 1.06, lat=-0.16)
    M["jump_kick"] = [(0, tk), (1, q1, "io"), (2, mix(q1, qx, 0.5), "in"), (3, qx, "out"), (5, add(qx, pr=(0, -1, 0)), "lin"), (7, add(qx, pr=(0, -1, 0)), "lin")]
    a1 = porta(com(tk, hr=(0.14, -0.26, 1.50), er=(-0.8, -0.6, 0.0), ch=(6, -2, 0)))
    ax = com(tk, pel=(0.02, 0, 1.10), pr=(4, 14, 0), ch=(-6, 8, 0), hd=(4, -14, 0), er=(0, -0.4, 1.0))
    ax = mao(h.punch(ax, "r", 1.0, -0.42, 1.06, lat=-0.17), "r", (0.5, 0, 1), (1, 0, -0.5))
    M["jump_punch"] = [(0, tk), (1, a1, "out"), (2, ax, "out3"), (4, add(ax, pr=(0, 1, 0)), "lin"), (6, add(ax, pr=(0, 1, 0)), "lin")]

    # ================================================================ QUEDA: tomba como estátua; LEVANTAR: senta, joelho, ergue
    LY = com(G, pel=(-0.40, 0, 0.17), pr=(12, -88, 0), ch=(2, -2, 0), hd=(0, 6, 0), fr=(0.30, -0.17, 0.12), ftr=(-10, -30, 0), kr=(0.1, -0.2, 1),
             fl=(0.38, 0.15, 0.12), ftl=(-10, -30, 0), kl=(0.1, 0.2, 1), hr=(-0.62, -0.46, 0.21), er=(0.0, -1.0, 0.3), hl=(-0.66, 0.42, 0.21), el=(0.0, 1.0, 0.3), clawr=0.6, fistl=0.4)
    d1 = com(hh, pel=(-0.12, 0, 0.95), pr=(12, -22, 0), ch=(2, -12, 0), hd=(0, -6, 0), fr=(0.26, -0.16, 0.14), ftr=(-12, -15, 0))
    d2 = com(d1, pel=(-0.24, 0, 0.84), pr=(12, -46, 0), ch=(2, -8, 0), hd=(0, 4, 0), fr=(0.36, -0.17, 0.32), kr=(1, -0.2, 0.6), ftr=(-10, -35, 0), fl=(-0.06, 0.14, 0.12), kl=(1, 0.2, 0.4))
    d3 = com(d2, pel=(-0.36, 0, 0.50), pr=(12, -70, 0), ch=(2, -4, 0), hd=(0, 10, 0), fr=(0.38, -0.17, 0.42), fl=(0.16, 0.14, 0.20), kl=(1, 0.2, 0.8))
    for kp, q in ((d1, 2 / 11), (d2, 4 / 11), (d3, 8 / 11)):
        for kk in ("hr", "hl", "er", "el"): kp[kk] = tuple(a + (b - a) * q for a, b in zip(hh[kk], LY[kk]))
    LYb = add(LY, pel=(0, 0, 0.03), pr=(0, 4, 0), fr=(0, 0, 0.04), fl=(0, 0, 0.03))
    M["knockdown"] = [(0, hh), (2, d1, "lin"), (4, d2, "lin"), (7, d3, "lin"), (10, LY, "in"), (11, LYb, "out"), (12, LY, "in"), (15, LY, "io")]
    u1 = com(LY, pel=(-0.38, 0, 0.17), pr=(12, -32, 0), ch=(2, 8, 0), hd=(0, -8, 0), hr=(-0.58, -0.36, 0.26), er=(-0.4, -0.6, 0.6), hl=(-0.54, 0.34, 0.26), el=(-0.4, 0.6, 0.6),
             fr=(0.16, -0.18, 0.10), ftr=(-10, -8, 0), fl=(0.10, 0.15, 0.12))
    u2 = com(CR, pel=(-0.18, 0, 0.42), pr=(12, 26, 0), ch=(2, 14, 0), hd=(-4, -20, 0), fr=(0.18, -0.19, ANK), fl=(-0.38, 0.15, 0.08), ftl=(-20, 60, 0), tol=60.0, kl=(1, 0.2, -0.9),
             hr=(0.26, -0.26, 0.62), er=(-0.4, -0.7, 0.2), hl=(0.06, 0.22, 0.68))
    u3 = com(CR, pel=(-0.06, 0, 0.66), pr=(12, 12, 0))
    M["getup"] = [(0, LY), (3, u1, "lin"), (7, u2, "lin"), (9, mix(u2, u3, 0.5), "lin"), (11, u3, "lin"), (14, g, "io"), (15, g, "lin")]

    # ================================================================ ENTRADA: estátua de braços cruzados, ergue o
    # rosto, abre os braços (abre a porta) e assume a guarda
    n0 = com(G, pel=(0, 0, 1.015), pr=(12, 0, 0), ch=(2, 4, 0), hd=(0, 14, 0), fr=(0.06, -0.13, ANK), fl=(-0.06, 0.13, ANK), ftl=(-18, 0, 0), kr=(1, -0.1, 0), kl=(1, 0.1, 0),
             hr=(0.24, 0.10, 1.32), er=(0.1, -1.0, -0.6), hl=(0.27, -0.10, 1.26), el=(0.1, 1.0, -0.6), fistr=0.4, fistl=0.4)
    n1 = com(n0, hd=(0, -2, 0), ch=(2, -2, 0))
    n2 = com(n1, ch=(2, -10, 0), hd=(0, -2, 0), hr=(0.30, -0.46, 1.24), er=(-0.5, -0.6, -0.8), hl=(0.22, 0.46, 1.28), el=(-0.5, 0.6, -0.8), fistr=0.0, fistl=0.0)
    n2 = mao(mao(n2, "r", (0.8, -0.6, 0.2), (0.2, 0, 1)), "l", (0.8, 0.6, 0.2), (0.2, 0, 1))
    n3 = porta(com(mix(n2, g, 0.5), pel=(0.04, 0, 0.99), fr=(0.20, -0.16, 0.15), wl=(0, 0, 0)))
    M["intro"] = [(0, n0), (4, n0, "lin"), (8, n1, "io"), (10, n1, "lin"), (15, n2, "io"), (18, n2, "lin"), (21, n3, "io"), (23, add(g, pel=(0.01, 0, -0.03)), "in"), (26, g, "io")]
    # ================================================================ VITÓRIA: cresce, abre os braços para o alto e fecha a porta com as palmas
    v0 = com(n1, hr=(0.20, -0.20, 1.30), hl=(0.18, 0.18, 1.30), er=(-0.5, -0.7, -0.6), el=(-0.5, 0.7, -0.6))
    v1 = com(n1, pel=(0, 0, 1.02), ch=(2, -12, 0), hd=(0, -14, 0), hr=(0.20, -0.52, 1.84), er=(-0.3, -1.0, -0.2), hl=(0.12, 0.50, 1.86), el=(-0.3, 1.0, -0.2), fistr=0.0, fistl=0.0)
    v1 = mao(mao(v1, "r", (0.3, -0.5, 1), (0.6, 0.6, 0.2)), "l", (0.3, 0.5, 1), (0.6, -0.6, 0.2))
    v3 = com(n1, ch=(2, -2, 0), hd=(0, 6, 0), hr=(0.36, -0.035, 1.36), er=(-0.1, -1.0, -0.5), hl=(0.36, 0.045, 1.36), el=(-0.1, 1.0, -0.5), fistr=0.0, fistl=0.0)
    v3 = mao(mao(v3, "r", (0.25, 0.0, 1), (0, 1, 0)), "l", (0.25, 0.0, 1), (0, -1, 0))
    M["victory"] = [(0, g), (3, com(mix(g, v0, 0.6), fr=(0.14, -0.14, 0.11)), "io"), (5, v0, "io"), (10, v1, "io"), (16, add(v1, ch=(0, -1, 0)), "io"), (22, v3, "io"), (27, add(v3, pel=(0, 0, -0.008)), "io")]

    # ================================================================ GOLPE DISTANTE (17): puxa o punho de longe atrás, finca
    # e enfia o braço reto na porta que se abriu na frente; fica com o braço lá dentro e puxa de volta com peso
    z1 = porta(com(G, pel=(-0.05, 0, 0.945), pr=(-2, -2, 0), ch=(-8, -2, 0), hd=(8, 2, 0), hr=(0.46, -0.15, 1.36), hl=(-0.02, 0.22, 1.28), el=(-1.0, 0.6, 0.0)))
    z2 = porta(com(z1, pel=(-0.08, 0, 0.925), pr=(-4, -2, 0), ch=(-10, -4, 0), hd=(12, 4, 0), hr=(0.48, -0.15, 1.38), hl=(-0.10, 0.24, 1.30)))
    zx = com(G, pel=(0.16, 0, 0.915), pr=(18, 8, 0), ch=(6, 4, 0), hd=(-10, -6, 0), fr=(0.34, -0.16, ANK), kr=(1, -0.18, 0.1),
             fl=(-0.24, 0.14, 0.115), ftl=(-24, 28, 0), tol=28.0, hr=(0.10, -0.30, 1.14), er=(-0.8, -0.6, -0.3), el=(0, 0.6, -0.8), fistr=1.0)
    zm = com(mix(z2, zx, 0.45), fr=(0.31, -0.16, 0.13), hl=(0.18, 0.12, 1.34), el=(-0.6, 0.7, -0.4))
    zx = h.punch(zx, "l", 1.0, 0.0, 1.06, lat=0.0)
    zy = h.punch(add(zx, pel=(0.03, 0, -0.01), ch=(0, 2, 0)), "l", 1.0, 0.0, 1.06, lat=0.0)
    zr = com(mix(zy, g, 0.35), hl=(0.50, 0.04, 1.34), el=(-0.4, 0.7, -0.6))
    M["special"] = [(0, g), (1, z1, "io"), (3, z2, "out"), (4, zm, "in"), (5, zx, "out3"), (6, zy, "lin"), (10, zy, "lin"), (12, zr, "io"), (14, mix(zr, g, 0.6), "io"), (16, g, "io")]

    # ================================================================ RECOLHER-SE EM LUZ (8): fecha os braços no peito, junta os pés, ergue o rosto
    e1 = com(G, pel=(0.0, 0, 0.90), pr=(12, 6, 0), ch=(2, 8, 0), hd=(0, 4, 0), hr=(0.30, -0.06, 1.14), er=(0, -1.0, -0.5), hl=(0.30, 0.06, 1.10), el=(0, 1.0, -0.5), fistr=0.5)
    e2 = com(n0, pel=(0, 0, 1.0), hd=(0, 8, 0), fr=(0.10, -0.13, 0.10), fl=(-0.10, 0.13, 0.10))
    e3 = com(n0, pel=(0, 0, 1.06), ch=(2, -6, 0), hd=(0, -18, 0), fr=(0.05, -0.11, 0.14), ftr=(-10, 35, 0), fl=(-0.04, 0.11, 0.14), ftl=(-14, 35, 0), tor=35.0, tol=35.0)
    M["limiar_recolhe"] = [(0, g), (2, e1, "io"), (4, e2, "io"), (6, e3, "out"), (8, add(e3, hd=(0, -2, 0)), "lin")]
    # ================================================================ DENTRO DO RAIO (2, laço): desce de pé, um joelho à frente e o punho armado
    w1 = com(tk, pel=(0, 0, 1.02), pr=(12, 14, 0), ch=(2, 10, 0), hd=(-2, -4, 0), fl=(0.30, 0.13, 0.46), ftl=(-12, 10, 0), kl=(1, 0.1, 0.8),
             fr=(-0.12, -0.16, 0.20), ftr=(-12, 45, 0), kr=(1, -0.1, 0.1), hr=(0.06, -0.34, 1.72), er=(-0.8, -0.7, 0.2), hl=(0.08, 0.34, 1.44), el=(-0.6, 0.8, 0.0), fistr=1.0, fistl=0.0)
    M["limiar_queda"] = [(0, w1), (2, w1, "lin")]
    # ================================================================ ATERRISSAGEM (16): joelho e punho de perto no chão; espera; ergue-se
    o1 = com(G, pel=(-0.02, 0, 0.45), pr=(12, 40, 0), ch=(2, 30, 0), hd=(-2, -36, 0), fl=(0.40, 0.16, ANK), ftl=(-14, 0, 0), kl=(1, 0.15, 1.0),
             fr=(-0.16, -0.18, 0.12), ftr=(-12, 62, 0), tor=55.0, kr=(1, -0.1, -0.5), hr=(0.42, -0.26, 0.10), er=(-0.3, -1.0, 0.5),
             hl=(-0.22, 0.34, 1.02), el=(-0.6, 0.7, 0.4), fistr=1.0, fistl=0.0)
    o2 = add(o1, pel=(0, 0, -0.025), ch=(0, 4, 0), hd=(0, -2, 0), hl=(-0.02, 0, 0.05))
    o3 = add(o1, pel=(0, 0, 0.0), ch=(0, -2, 0), hd=(0, -8, 0))
    o4 = porta(com(CR, pel=(0.0, 0, 0.68), pr=(12, 14, 0), ch=(2, 10, 0), hd=(-4, -16, 0), fr=(0.06, -0.17, 0.12), ftr=(-12, 20, 0), tor=15.0, kr=(1, -0.2, 0.2), fl=(0.10, 0.15, ANK), ftl=(-24, 0, 0), tol=0.0, kl=(1, 0.2, 0.2),
                   hr=(0.38, -0.22, 0.94), hl=(0.18, 0.10, 0.92)))
    o4 = com(o4, fl=(0.30, 0.15, ANK), fr=(-0.06, -0.17, 0.12))
    o5 = porta(com(G, pel=(0.06, 0, 0.86), pr=(12, 6, 0), ch=(2, 4, 0), hd=(-4, -8, 0), fl=(0.10, 0.15, 0.10), fr=(0.12, -0.17, 0.16), hr=(0.40, -0.18, 1.12), hl=(0.22, 0.04, 1.02)))
    M["limiar_pouso"] = [(0, o1), (1, o2, "out"), (4, o3, "io"), (7, o3, "lin"), (10, o4, "io"), (12, o5, "io"), (13, com(mix(o5, g, 0.6), fr=(0.24, -0.16, ANK), fl=(-0.08, 0.14, 0.14)), "io"), (15, g, "io")]
    return M


def _andar(back):
    """anda no lugar, solene: passo inteiro, calcanhar primeiro, o pé no chão corre para trás na velocidade do jogo
    (63 px/s à frente com "vel_andar" .72; a tira toca a 1.2x). O laço começa com o pé da frente recém-plantado: é quase a guarda."""
    T = 18 / 15 / 1.2; DUTY = 0.62
    vel = (63.0 if not back else 50.0) / 63.0 / 1.05
    A = vel * T * DUTY / 2; LIFT = 0.085 if not back else 0.06

    def pe(p):
        p %= 1.0
        if p < DUTY: return 1 - 2 * p / DUTY, 0.0, 0.0, 0.0
        q = (p - DUTY) / (1 - DUTY)
        s = -1 + 2 * (q * q * (3 - 2 * q))
        pitch = 32 * max(0.0, 1 - q * 2.2) - 16 * max(0.0, (q - 0.55) / 0.45)       # sai pela ponta, chega pelo calcanhar
        return s, LIFT * math.sin(math.pi * q) ** 0.9, pitch, q

    def ex(f, P):
        ph = (f - 1) / 36.0
        if back: ph = -ph      # ao contrário: o pé da frente levanta e recua
        P = dict(P)
        for key, o, ft, lat, yaw in (("fr", 0.0, "ftr", -0.15, -12), ("fl", 0.5, "ftl", 0.13, -22)):
            s, lift, pitch, q = pe(ph + o)
            P[key] = (0.01 + A * s, lat, ANK + lift + (0.03 if pitch > 8 else 0.0) * min(1, pitch / 32))
            P[ft] = (yaw, pitch, 0)
        w = 2 * math.pi * ph
        P["pel"] = (0.015 if not back else -0.015, 0.012 * math.sin(w), 0.975 - 0.020 * (0.5 + 0.5 * math.cos(2 * w)))
        P["pr"] = (10 + 5 * math.cos(w), 2 if not back else -2, 0)
        P["ch"] = (4 - 6 * math.cos(w), 0 if not back else -3, 0)
        P["hd"] = (-4 + 1.5 * math.cos(w), 0 if not back else 4, 0)
        a, b, c = P["hr"]; P["hr"] = (a - 0.015 * math.cos(w), b, c + 0.010 * math.sin(2 * w))
        a, b, c = P["hl"]; P["hl"] = (a + 0.015 * math.cos(w), b, c + 0.010 * math.sin(2 * w))
        return P
    return ex


EXTRA = {"walk_fwd": _andar(False), "walk_back": _andar(True)}
