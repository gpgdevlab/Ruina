"""Odrane v3 (18/12, terceira passada): as 23 ações refeitas do zero, com a lógica de movimento das folhas de
referência (contagem de desenhos, antecipação, membro esticado no ativo, peso, leitura de perfil).
Sistema de poses: Rig/IK/make_action do morrowen_anim_sf.py (só leitura). Só rotações + posição da bacia:
nenhum osso muda de escala (sem smear). Giro do peito (bacia + peito) fica entre -12 e +38 graus
(0 = de perfil para o oponente; a câmera está a 70 graus do peito em 0): nunca de frente nem de costas.
uso: ~/bvenv/bin/python odrane_v3.py -- [--only a,b] [--src blend] [--out blend]
"""
import sys, os, math
import bpy
from mathutils import Vector
sys.path.insert(0, "/home/ruina/work/scripts")
from morrowen_anim_sf import Rig, make_action, add, mix, C, W

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d=None):
    return ARGS[ARGS.index("--" + n) + 1] if "--" + n in ARGS else d
ONLY = [x for x in (arg("only", "") or "").split(",") if x]
SRC = arg("src", "/root/blends6/out/odrane/o_anim.blend")
OUTB = arg("out", "/root/anim3/odrane/anim_v3.blend")
RIG = None
YAWLOG = {}


def S(base, **kw):
    d = dict(base); d.update(kw); return d


def norm(v):
    l = math.sqrt(sum(x * x for x in v)); return tuple(x / l for x in v)


def joint(P, bone):
    _, _, H = RIG.solve(P)
    return C(H[bone])


def straight(P, side, d, kind="arm", extra=0.20):
    """membro totalmente esticado na direção d (f,l,u) a partir do ombro/quadril da pose P."""
    root = joint(P, ("upperarm_" if kind == "arm" else "thigh_") + side)
    L = sum(RIG.len[kind + "_" + side]) + extra
    d = norm(d)
    T = tuple(r + L * x for r, x in zip(root, d))
    Q = dict(P); Q[("h" if kind == "arm" else "f") + side] = T
    return Q


# ====================================================================== guarda (perfil, punho no queixo)
ST = dict(
    pel=(0.0, 0.0, 0.85), pr=(18, 3, -2), ch=(8, 8, 0), hd=(-22, -8, 0),
    fl=(0.27, 0.20, 0.085), ftl=(-6, 0, 0), kl=(1, 0.25, 0), tol=0.0,
    fr=(-0.24, -0.17, 0.085), ftr=(34, 0, 0), kr=(0.85, -0.55, 0), tor=0.0,
    hl=(0.40, 0.13, 1.25), el=(-0.25, 0.55, -1.0),
    hr=(0.21, -0.06, 1.33), er=(-0.35, -0.55, -1.0),
    cvl=(0, 0, 0), cvr=(0, 0, 0), wl=(0, -10, 0), wr=(0, 0, 0), twl=0.0, twr=0.0, fist=1.0, claw=0.0,
    fistl=1.0, fistr=1.0, clawl=0.0, clawr=0.0,
)
CR = S(ST, pel=(-0.04, 0.0, 0.53), pr=(18, 18, -2), ch=(8, 12, 0), hd=(-22, -26, 0),
       fl=(0.34, 0.21, 0.085), ftl=(-8, 0, 0), kl=(1, 0.35, 0.15),
       fr=(-0.30, -0.20, 0.10), ftr=(34, 24, 0), kr=(0.9, -0.5, 0.0), tor=26.0,
       hl=(0.42, 0.13, 0.95), el=(-0.2, 0.6, -1.0), hr=(0.24, -0.05, 1.02), er=(-0.3, -0.6, -1.0))


def moves():
    M = {}; EV = {}; XK = {}
    # ------------------------------------------------------------ idle: joelhos vivos (bacia +-1,5 cm), guarda fixa
    b1 = add(ST, pel=(0, 0, -0.016), ch=(0, 2, 0), hl=(0, 0, -0.012), hr=(0, 0, -0.012))
    b2 = add(ST, pel=(0.003, 0, -0.004), hl=(0.004, 0, 0.004), hr=(0.002, 0, 0.004))
    M["idle"] = [(1, ST), (9, b1, "io"), (17, ST, "io"), (24, b2, "io"), (31, ST, "io")]
    M["walk_fwd"] = [(1, ST), (31, ST)]
    M["walk_back"] = [(1, ST), (33, ST)]
    # ------------------------------------------------------------ agachados
    cb = add(CR, pel=(0, 0, -0.012), ch=(0, 2, 0), hl=(0, 0, -0.01), hr=(0, 0, -0.01))
    M["crouch"] = [(1, CR), (16, cb, "io"), (31, CR, "io")]
    M["crouch_down"] = [(1, mix(ST, CR, 0.40)), (3, mix(ST, CR, 0.85), "out"), (5, CR, "out")]
    cbl = S(CR, pel=(-0.07, 0.0, 0.51), ch=(8, 18, 0), hd=(-22, -30, 0),
            hl=(0.30, 0.15, 1.06), el=(0.30, 0.65, -0.5), wl=(0, -30, 0),
            hr=(0.25, -0.05, 1.02), er=(0.2, -0.6, -0.8))
    M["crouch_block"] = [(1, mix(CR, cbl, 0.6), "out"), (3, add(cbl, pel=(-0.012, 0, -0.008)), "out"), (5, cbl, "io")]
    # ------------------------------------------------------------ defesa: antebraços na frente do rosto, de perfil
    bl = S(ST, pel=(-0.05, 0.0, 0.83), pr=(16, 6, -2), ch=(8, 12, 0), hd=(-22, -16, 0),
           hl=(0.30, 0.15, 1.46), el=(0.35, 0.7, -0.4), wl=(0, -30, 0),
           hr=(0.25, -0.05, 1.42), er=(0.3, -0.6, -0.6))
    M["block"] = [(1, mix(ST, bl, 0.6), "out"), (3, add(bl, pel=(-0.012, 0, -0.006)), "out"), (5, bl, "io")]
    M.update(golpes())
    # ------------------------------------------------------------ dano alto: cabeça e tronco para trás, dobra na cintura
    hh = S(ST, pel=(-0.09, 0.0, 0.84), pr=(16, -8, 2), ch=(6, -16, 4), hd=(-22, -22, 6),
           hl=(0.06, 0.28, 1.40), el=(-0.6, 0.6, -0.2), hr=(-0.08, -0.24, 1.32), er=(-0.6, -0.6, -0.2),
           fl=(0.25, 0.20, 0.085), ftl=(-6, -8, 0))
    M["hit_high"] = [(1, ST), (3, hh, "out3"), (6, add(hh, pel=(-0.012, 0, 0), ch=(0, -2, 0)), "lin"),
                     (9, mix(hh, ST, 0.45), "io"), (13, ST, "io")]
    # dano baixo: dobra para a frente na barriga
    hb = S(ST, pel=(-0.08, 0.0, 0.81), pr=(16, 14, 0), ch=(6, 26, 0), hd=(-20, -4, 0),
           hl=(0.26, 0.14, 1.00), el=(-0.3, 0.6, -1.0), hr=(0.18, -0.06, 1.02), er=(-0.3, -0.6, -1.0),
           fl=(0.25, 0.20, 0.085))
    M["hit_low"] = [(1, ST), (3, hb, "out3"), (6, add(hb, pel=(-0.012, 0, 0), ch=(0, 2, 0)), "lin"),
                    (9, mix(hb, ST, 0.45), "io"), (13, ST, "io")]
    # ------------------------------------------------------------ queda: arco para trás, deita de costas (tanque no chão)
    kd1 = S(hh, pel=(-0.22, 0.0, 0.84), pr=(14, -26, 4), ch=(4, -18, 4), hd=(-16, -20, 6),
            fl=(0.20, 0.20, 0.25), kl=(1, 0.2, 0.4), ftl=(-6, 20, 0), fr=(-0.32, -0.18, 0.085),
            hl=(-0.04, 0.42, 1.58), el=(-0.6, 0.5, 0.2), hr=(-0.22, -0.42, 1.52), er=(-0.6, -0.5, 0.2))
    kd2 = S(kd1, pel=(-0.46, 0.0, 0.62), pr=(12, -50, 4), ch=(4, -12, 4), hd=(-14, -6, 4),
            fl=(0.10, 0.22, 0.50), kl=(1, 0.2, 0.6), ftl=(-6, -10, 0), fr=(-0.30, -0.20, 0.30), kr=(1, -0.4, 0.5),
            hl=(-0.10, 0.48, 1.12), el=(-0.4, 0.6, 0.6), hr=(-0.50, -0.44, 0.96), er=(-0.4, -0.6, 0.6))
    kd3 = S(kd2, pel=(-0.70, 0.0, 0.26), pr=(8, -80, 2), ch=(2, -6, 2), hd=(-10, 10, 0),
            fl=(-0.18, 0.24, 0.48), kl=(0.6, 0.2, 1.0), ftl=(-8, -40, 0), fr=(-0.34, -0.22, 0.30), kr=(0.5, -0.4, 1.0),
            hl=(-0.80, 0.52, 0.46), el=(0.2, 0.6, 1.0), hr=(-0.96, -0.50, 0.40), er=(0.2, -0.6, 1.0))
    kd4 = S(kd3, pel=(-0.80, 0.0, 0.20), pr=(6, -92, 2), ch=(2, -4, 0), hd=(-8, 14, 0),
            fl=(-0.12, 0.26, 0.22), kl=(0.3, 0.3, 1.0), ftl=(-10, -30, 0), fr=(-0.34, -0.26, 0.10), kr=(0.3, -0.4, 1.0),
            hl=(-1.05, 0.58, 0.20), el=(0.2, 0.6, 1.0), hr=(-1.18, -0.56, 0.18), er=(0.2, -0.6, 1.0))
    kd5 = add(kd4, pel=(0, 0, 0.035), pr=(0, 5, 0), fl=(0, 0, 0.05), hl=(0, 0, 0.03), hr=(0, 0, 0.03))
    M["knockdown"] = [(1, ST), (3, hh, "out3"), (7, kd1, "io"), (13, kd2, "in"), (18, kd3, "in"), (21, kd4, "in"),
                      (24, kd5, "out"), (27, kd4, "in"), (33, kd4, "lin")]
    # ------------------------------------------------------------ levantar: 4 desenhos (rola, apoia, joelho, guarda)
    g1 = S(kd4, pel=(-0.78, 0.0, 0.28), pr=(-20, -60, 30), ch=(-6, 10, 8), hd=(-6, 0, 0),
           fl=(-0.30, 0.30, 0.20), kl=(0.5, 0.6, 0.6), fr=(-0.56, -0.30, 0.12),
           hl=(-0.60, 0.50, 0.12), el=(0.2, 0.7, 0.6), hr=(-0.90, -0.40, 0.30))
    g2 = S(ST, pel=(-0.72, 0.0, 0.44), pr=(16, 46, 0), ch=(6, 20, 0), hd=(-22, -30, 0),
           fl=(-0.46, 0.20, 0.085), ftl=(-8, 0, 0), kl=(1, 0.3, 0.3),
           fr=(-0.95, -0.18, 0.14), ftr=(30, 40, 0), kr=(0.3, -0.3, -1.0), tor=40.0,
           hl=(-0.40, 0.30, 0.10), el=(-0.6, 0.6, 0.6), fistl=0.2, clawl=1.0, hr=(-0.38, -0.12, 0.60), er=(-0.3, -0.6, -1.0))
    g3 = S(g2, pel=(-0.72, 0.0, 0.64), pr=(18, 26, 0), ch=(8, 16, 0), hd=(-22, -16, 0),
           fr=(-0.90, -0.18, 0.09), ftr=(34, 10, 0), kr=(0.9, -0.5, 0.0), tor=10.0,
           hl=(-0.26, 0.20, 0.80), el=(-0.4, 0.6, -0.8), fistl=1.0, clawl=0.0, hr=(-0.46, -0.10, 1.00))
    end = add(ST, pel=(-0.72, 0, 0), fl=(-0.72, 0, 0), fr=(-0.72, 0, 0), hl=(-0.72, 0, 0), hr=(-0.72, 0, 0))
    M["getup"] = [(1, kd4), (5, g1, "io"), (9, g1, "lin"), (14, g2, "io"), (18, g2, "lin"), (23, g3, "io"),
                  (27, mix(g3, end, 0.75), "io"), (31, end, "io")]
    # ------------------------------------------------------------ pulo: agacha, sobe esticado, encolhe, desce
    sq = S(ST, pel=(0.0, 0.0, 0.70), pr=(18, 16, -2), ch=(8, 14, 0), hd=(-22, -24, 0),
           hl=(0.34, 0.16, 1.04), hr=(0.16, -0.10, 1.10), kl=(1, 0.3, 0.1), kr=(0.9, -0.5, 0.1))
    up = S(ST, pel=(0.0, 0.0, 1.02), pr=(18, -2, -2), ch=(8, 0, 0), hd=(-22, -4, 0),
           fl=(0.10, 0.18, 0.16), ftl=(-6, 40, 0), kl=(1, 0.2, 0), fr=(-0.14, -0.16, 0.14), ftr=(30, 45, 0), kr=(1, -0.4, 0),
           hl=(0.36, 0.20, 1.52), el=(-0.3, 0.6, -0.6), hr=(0.14, -0.20, 1.56), er=(-0.3, -0.6, -0.6))
    tuck = S(up, pel=(0.0, 0.0, 0.93), pr=(18, 18, 0), ch=(8, 20, 0), hd=(-22, -26, 0),
             fl=(0.24, 0.18, 0.52), ftl=(-6, 20, 0), kl=(1, 0.2, 0.6), fr=(0.02, -0.18, 0.46), ftr=(30, 26, 0), kr=(1, -0.3, 0.6),
             hl=(0.46, 0.14, 1.20), el=(-0.2, 0.6, -1.0), hr=(0.26, -0.10, 1.20), er=(-0.2, -0.6, -1.0))
    land = S(ST, pel=(0.0, 0.0, 0.96), pr=(18, 6, 0), ch=(8, 8, 0), hd=(-22, -12, 0),
             fl=(0.22, 0.20, 0.17), ftl=(-6, 18, 0), kl=(1, 0.2, 0.1), fr=(-0.18, -0.18, 0.15), ftr=(34, 20, 0), kr=(1, -0.4, 0.1),
             hl=(0.42, 0.22, 1.34), el=(-0.3, 0.7, -0.6), hr=(0.20, -0.20, 1.34), er=(-0.3, -0.7, -0.6))
    M["jump"] = [(1, sq), (4, mix(sq, up, 0.6), "out"), (7, up, "out"), (11, mix(up, tuck, 0.6), "io"), (15, tuck, "out"),
                 (19, add(tuck, fl=(0, 0, 0.02), fr=(0, 0, 0.02)), "io"), (24, mix(tuck, land, 0.6), "io"), (29, land, "out")]
    # chute no ar: perna da frente esticada para a frente e para baixo, a outra encolhida, tronco para trás
    jk0 = S(tuck, fl=(0.22, 0.17, 0.66), kl=(1, 0.0, 0.9), pr=(18, 6, 0), ch=(8, 6, 0))
    jk1 = straight(S(tuck, pr=(14, -12, -2), ch=(6, -2, 0), hd=(-20, 8, 0), ftl=(-6, -45, 0), kl=(0.3, 0.1, 1.0),
                     fr=(-0.02, -0.18, 0.54), kr=(1, -0.3, 0.5),
                     hl=(0.30, 0.26, 1.32), el=(-0.4, 0.7, -0.6), hr=(0.06, -0.24, 1.26)), "l", (1.0, 0.02, -0.55), "leg")
    M["jump_kick"] = [(1, tuck), (3, jk0, "out"), (6, mix(jk0, jk1, 0.55), "lin"), (8, jk1, "out3"),
                      (11, add(jk1, pel=(0.01, 0, 0)), "lin"), (15, add(jk1, pel=(0.012, 0, 0)), "lin")]
    # soco no ar: marretada do braço de perto (visível), corpo compacto
    jp0 = S(tuck, hr=(0.06, -0.20, 1.48), er=(-0.6, -0.5, 0.4), ch=(8, 12, 0))
    jp1 = straight(S(tuck, pel=(0.10, 0.0, 0.93), pr=(4, 12, -2), ch=(-8, 10, 0), hd=(4, -14, 0),
                     fl=(0.12, 0.18, 0.50), fr=(-0.10, -0.18, 0.48),
                     hl=(0.22, 0.16, 1.24), er=(-0.2, -0.7, -0.3)), "r", (1.0, -0.04, -0.16))
    M["jump_punch"] = [(1, tuck), (3, jp0, "out"), (5, mix(jp0, jp1, 0.55), "lin"), (7, jp1, "out3"),
                       (9, add(jp1, pel=(0.01, 0, 0)), "lin"), (11, add(jp1, pel=(0.012, 0, 0)), "lin")]
    # ------------------------------------------------------------ especial: arremessa a âncora com a mão da frente e puxa a corrente
    w0 = S(ST, pel=(-0.05, 0.0, 0.83), pr=(6, 0, -2), ch=(-4, -6, 0), hd=(-2, -4, 0),
           hl=(-0.04, 0.22, 1.80), el=(-0.5, 0.3, 0.8), twl=-20.0, wl=(0, 20, 0),
           hr=(0.14, -0.08, 1.24), er=(-0.4, -0.6, -1.0), fl=(0.25, 0.20, 0.10), tol=6.0)
    w1 = S(w0, pel=(-0.09, 0.0, 0.82), pr=(4, -4, -2), ch=(-6, -8, 0), hd=(0, 0, 0),
           hl=(-0.10, 0.22, 1.82), fl=(0.20, 0.20, 0.16), ftl=(-6, 16, 0), kl=(1, 0.2, 0.4))
    mid = S(ST, pel=(0.05, 0.0, 0.83), pr=(12, 6, -2), ch=(8, 4, 0), hd=(-16, -6, 0),
            hl=(0.24, 0.22, 1.66), el=(-0.7, 0.5, 0.0), fl=(0.36, 0.20, 0.085), ftl=(-6, 0, 0), tol=0.0,
            hr=(0.16, -0.07, 1.24))
    rel = straight(S(ST, pel=(0.12, 0.0, 0.82), pr=(24, 8, -2), ch=(14, 10, -2), hd=(-34, -10, 0),
                     el=(-0.2, 0.5, -1.0), twl=-30.0, fistl=0.0, clawl=0.6, wl=(0, 0, 0),
                     hr=(0.22, -0.04, 1.20), fl=(0.40, 0.20, 0.085), fr=(-0.18, -0.17, 0.10), ftr=(20, 20, 0), tor=18.0,
                     kr=(1, -0.4, 0.1)), "l", (1.0, 0.0, 0.02))
    fol = add(rel, pel=(0.02, 0, -0.01), ch=(0, 3, 0))
    grab = S(rel, pel=(0.08, 0.0, 0.82), pr=(16, 8, -2), ch=(4, 8, 0), hd=(-20, -10, 0), fistl=1.0, clawl=0.0,
             hl=(0.62, 0.12, 1.22), el=(-0.2, 0.5, -1.0), hr=(0.54, -0.02, 1.20), er=(-0.2, -0.5, -1.0), twl=0.0)
    haul = S(grab, pel=(-0.10, 0.0, 0.81), pr=(16, -6, -2), ch=(4, -10, 0), hd=(-20, 4, 0),
             hl=(0.16, 0.14, 1.08), hr=(0.04, -0.06, 1.06), fl=(0.36, 0.20, 0.085), fr=(-0.26, -0.17, 0.085),
             ftr=(34, 0, 0), tor=0.0, kr=(0.85, -0.55, 0))
    M["special"] = [(1, ST), (5, w0, "io"), (9, w1, "out"), (12, w1, "lin"), (15, mid, "in"), (17, rel, "out3"),
                    (20, fol, "out"), (24, grab, "io"), (27, grab, "lin"), (31, haul, "io"), (34, mix(haul, ST, 0.6), "io"), (37, ST, "io")]
    EV["special"] = {"lancar": (17 - 1) // 2}
    XK["special"] = {"pulso": [(1, 1.0), (8, 1.0), (14, 2.4), (17, 3.0), (20, 1.4), (27, 2.2), (31, 1.0)]}
    # ------------------------------------------------------------ vitória: ergue o braço do arpão, punho no peito
    v1 = S(ST, pel=(0.0, 0.0, 0.84), pr=(20, 4, -2), ch=(10, 2, 0), hd=(-26, -6, 0),
           hl=(0.30, 0.22, 1.50), el=(-0.6, 0.6, 0.2), hr=(0.16, -0.10, 1.26))
    v2 = straight(S(ST, pel=(0.02, 0.0, 0.86), pr=(22, -2, -2), ch=(12, -6, 0), hd=(-30, -16, 4),
                    fl=(0.24, 0.20, 0.085), fr=(-0.22, -0.17, 0.085), kl=(1, 0.25, 0.0),
                    wl=(0, 0, 0), twl=-40.0, hr=(0.18, -0.08, 1.30), er=(-0.4, -0.6, -1.0)), "l", (0.25, 0.10, 1.0))
    v3 = add(v2, ch=(0, -2, 0), hd=(0, -4, 0), pel=(0, 0, 0.005))
    M["victory"] = [(1, ST), (6, v1, "io"), (10, v2, "out3"), (13, add(v2, pel=(0, 0, -0.012)), "io"), (20, v3, "io"),
                    (28, v2, "io"), (35, v3, "io"), (41, v2, "io")]
    XK["victory"] = {"pulso": [(1, 1.0), (9, 1.0), (11, 3.0), (16, 1.0), (24, 2.6), (29, 1.0), (35, 2.6), (41, 1.2)]}
    # ------------------------------------------------------------ intro: emerge curvado, sacode a água, arma a guarda
    i0 = S(CR, pel=(-0.02, 0.0, 0.62), pr=(18, 34, 0), ch=(4, 36, 0), hd=(-22, 26, 0),
           hl=(0.20, 0.26, 0.64), el=(-0.6, 0.6, 0.2), hr=(0.10, -0.24, 0.64), er=(-0.6, -0.6, 0.2),
           fl=(0.18, 0.20, 0.085), fr=(-0.18, -0.18, 0.085), tor=0.0, ftr=(34, 0, 0))
    i1 = S(ST, pel=(-0.02, 0.0, 0.86), pr=(18, 2, 0), ch=(8, -4, 0), hd=(-22, -10, 16),
           hl=(0.22, 0.30, 1.02), el=(-0.6, 0.6, -0.2), hr=(0.08, -0.30, 1.02), er=(-0.6, -0.6, -0.2),
           fl=(0.18, 0.20, 0.085), fr=(-0.18, -0.18, 0.085))
    i2 = S(i1, hd=(-22, -10, -16), ch=(8, -4, -4))
    i3 = S(ST, hl=(0.42, 0.14, 1.40), el=(-0.3, 0.6, -0.6), hr=(0.26, -0.04, 1.36), ch=(10, 4, 0))
    M["intro"] = [(1, i0), (5, add(i0, pel=(0, 0, 0.01)), "io"), (12, i1, "io"), (16, i2, "io"), (20, i1, "io"),
                  (23, i2, "io"), (27, i3, "io"), (33, ST, "io")]
    XK["intro"] = {"pulso": [(1, 0.3), (8, 0.3), (14, 1.0), (27, 2.2), (33, 1.0)]}
    return M, EV, XK


def golpes():
    M = {}
    # ------------------------------------------------ JAB (fraco): antecipação curta, braço do arpão esticado no ombro
    ja = add(ST, pel=(-0.025, 0.0, -0.01), pr=(-3, 0, 0), ch=(-3, 0, 0), hl=(-0.07, 0.0, 0.03))
    js = straight(S(ST, pel=(-0.02, 0.0, 0.845), pr=(22, 5, -2), ch=(14, 6, -2), hd=(-34, -8, 0),
                    el=(-0.2, 0.4, -1.0), twl=-45.0, wl=(0, -5, 0), hr=(0.24, -0.06, 1.34),
                    fl=(0.29, 0.20, 0.085), kl=(1, 0.25, 0.1)), "l", (1.0, 0.0, 0.0))
    M["jab"] = [(1, ST), (3, ja, "io"), (5, js, "out3"), (7, add(js, pel=(0.012, 0, 0)), "lin"),
                (10, mix(js, ST, 0.35), "io"), (14, mix(js, ST, 0.8), "io"), (19, ST, "io")]
    # ------------------------------------------------ CROSS (forte): ombro de perto recua (visível), passo, braço esticado
    cl = S(ST, pel=(-0.05, 0.0, 0.83), pr=(24, 4, -2), ch=(14, 8, 0), hd=(-36, -8, 0),
           hr=(0.10, -0.12, 1.34), er=(-0.4, -0.6, -0.9),
           hl=(0.38, 0.13, 1.30), fr=(-0.25, -0.17, 0.085))
    cd = straight(S(ST, pel=(0.34, 0.0, 0.78), pr=(4, 8, -4), ch=(-12, 8, -2), hd=(6, -10, 0),
                    er=(0.0, -0.6, -1.0), twr=-40.0,
                    hl=(0.30, 0.10, 1.34), el=(-0.4, 0.5, -0.9),
                    fl=(0.58, 0.20, 0.085), kl=(1, 0.2, 0.15),
                    fr=(-0.02, -0.15, 0.13), ftr=(12, 36, 0), tor=40.0, kr=(1.0, -0.15, 0.3)), "r", (1.0, 0.0, 0.0))
    c1 = mix(cl, cd, 0.30); c1["hr"] = (0.22, -0.10, 1.34)
    c2 = mix(cl, cd, 0.65); c2["hr"] = (0.44, -0.07, 1.34)
    M["cross"] = [(1, ST), (5, cl, "io"), (7, add(cl, pel=(-0.01, 0, 0)), "lin"), (9, c2 if False else c1, "in"), (10, c2, "lin"),
                  (11, cd, "out3"), (13, add(cd, pel=(0.012, 0, 0)), "lin"),
                  (16, mix(cd, ST, 0.35), "io"), (20, mix(cd, ST, 0.8), "io"), (25, ST, "io")]
    # ------------------------------------------------ KICK_FRONT: perna da frente, joelho recolhe, estica na altura do quadril
    kw = S(ST, pel=(-0.13, 0.0, 0.84), pr=(18, 0, -2), ch=(8, 2, 0), hd=(-22, -4, 0),
           fl=(0.27, 0.20, 0.10), ftl=(-6, 10, 0), tol=10.0, hl=(0.38, 0.14, 1.27), hr=(0.20, -0.07, 1.33))
    kc = S(kw, pel=(-0.15, 0.0, 0.85), pr=(18, -6, -2), ch=(8, -6, 0), hd=(-22, 6, 0),
           fl=(0.16, 0.19, 0.52), ftl=(-6, 30, 0), kl=(1.0, 0.0, 0.6), tol=0.0,
           hl=(0.34, 0.18, 1.30), el=(-0.3, 0.6, -0.8), hr=(0.14, -0.12, 1.30))
    kx = straight(S(kc, pel=(-0.15, 0.0, 0.85), pr=(18, -12, -2), ch=(8, -10, 0), hd=(-22, 14, 0),
                    ftl=(-6, -40, 0), kl=(0.3, 0.0, 1.0),
                    hl=(0.30, 0.22, 1.28), el=(-0.5, 0.6, -0.5), hr=(0.08, -0.16, 1.28)), "l", (1.0, 0.0, 0.06), "leg")
    kb = S(kc, fl=(0.22, 0.19, 0.42))
    M["kick_front"] = [(1, ST), (3, mix(ST, kw, 0.6), "io"), (5, kw, "io"), (7, mix(kw, kc, 0.5), "lin"), (9, kc, "lin"),
                       (11, kx, "out3"), (13, add(kx, pel=(0.008, 0, 0)), "lin"), (15, add(kx, pel=(0.004, 0, 0)), "lin"),
                       (17, mix(kx, kb, 0.5), "io"), (19, kb, "io"), (21, mix(kb, kw, 0.5), "io"), (24, mix(kw, ST, 0.3), "io"), (27, mix(kw, ST, 0.8), "io"),
                       (29, ST, "io")]
    # ------------------------------------------------ KICK_ROUND: perna de trás (perto da câmera), quadril vai sobre o pé da frente
    # o pé de apoio fica fixo, o joelho sobe na frente do corpo, a perna estica na altura da cabeça e o tronco tomba para trás
    rw = S(ST, pel=(0.22, 0.0, 0.83), pr=(22, 2, -2), ch=(10, 4, 0), hd=(-28, -4, 0),
           fr=(-0.20, -0.17, 0.14), ftr=(34, 24, 0), tor=30.0, kr=(0.9, -0.5, 0.2),
           hl=(0.38, 0.15, 1.26), hr=(0.18, -0.08, 1.30))
    rc = S(rw, pel=(0.38, 0.0, 0.84), pr=(10, -4, -2), ch=(16, -2, 0), hd=(-26, 8, 0),
           fr=(0.22, -0.12, 0.56), ftr=(10, 30, 0), tor=0.0, kr=(1.0, -0.1, 0.35),
           ftl=(20, 0, 0), hl=(0.32, 0.20, 1.28), el=(-0.4, 0.6, -0.6), hr=(0.08, -0.14, 1.28))
    rx = straight(S(rc, pel=(0.36, 0.0, 0.845), pr=(4, -22, -2), ch=(18, -14, 0), hd=(-24, 30, 0),
                    ftr=(0, -30, 0), kr=(0.4, 0.0, 1.0), ftl=(30, 0, 0),
                    hl=(0.18, 0.24, 1.18), el=(-0.5, 0.6, -0.4), hr=(-0.06, -0.20, 1.20), er=(-0.4, -0.6, -0.6)),
                  "r", (0.80, 0.04, 0.60), "leg")
    rb = S(rc, pel=(0.37, 0.0, 0.84), fr=(0.12, -0.14, 0.46))
    rd = S(rw, pel=(0.18, 0.0, 0.83), fr=(-0.20, -0.17, 0.10), ftr=(34, 10, 0), tor=12.0)
    M["kick_round"] = [(1, ST), (4, mix(ST, rw, 0.6), "io"), (7, rw, "io"), (9, mix(rw, rc, 0.5), "lin"), (11, rc, "lin"),
                       (13, rx, "out3"), (15, add(rx, pel=(0.008, 0, 0)), "lin"), (17, add(rx, pel=(0.004, 0, 0)), "lin"),
                       (19, mix(rx, rb, 0.55), "io"), (21, rb, "io"), (23, mix(rb, rd, 0.5), "io"), (26, rd, "io"),
                       (29, mix(rd, ST, 0.6), "io"), (33, ST, "io")]
    # ------------------------------------------------ CROUCH_PUNCH: soco curto do braço do arpão, agachado
    cp0 = add(CR, pel=(-0.02, 0, -0.005), hl=(-0.06, 0, 0.02), ch=(-3, 0, 0))
    cp1 = straight(S(CR, pel=(0.04, 0.0, 0.52), pr=(22, 16, -2), ch=(14, 10, -2), hd=(-34, -22, 0),
                     el=(-0.2, 0.5, -1.0), twl=-40.0, hr=(0.24, -0.05, 1.02), fl=(0.38, 0.21, 0.085)), "l", (1.0, 0.0, -0.05))
    M["crouch_punch"] = [(1, CR), (3, cp0, "io"), (5, cp1, "out3"), (7, add(cp1, pel=(0.01, 0, 0)), "lin"),
                         (10, mix(cp1, CR, 0.45), "io"), (15, CR, "io")]
    # ------------------------------------------------ CROUCH_KICK (rasteira): corpo baixo, perna da frente longa e rente ao chão
    s0 = S(CR, pel=(-0.10, 0.0, 0.42), pr=(18, 14, -2), ch=(8, 6, 0), hd=(-22, -16, 0),
           fl=(0.24, 0.21, 0.10), kl=(1, 0.3, 0.4), ftl=(-6, 10, 0),
           fr=(-0.34, -0.20, 0.10), ftr=(34, 30, 0), tor=34.0,
           hl=(0.30, 0.18, 0.84), el=(-0.3, 0.6, -0.8), hr=(0.30, -0.24, 0.50), er=(-0.4, -0.6, 0.0),
           fistr=0.2, clawr=1.0)
    s1 = S(s0, fl=(0.18, 0.21, 0.10), kl=(1.0, 0.2, 0.4))
    sx = straight(S(s0, pel=(-0.12, 0.0, 0.38), pr=(18, 8, -4), ch=(8, 0, 0), hd=(-22, -8, 0),
                    ftl=(-6, -10, 30), kl=(0.2, 0.0, 1.0), hl=(0.24, 0.20, 0.80)), "l", (1.0, 0.0, -0.36), "leg")
    M["crouch_kick"] = [(1, CR), (3, mix(CR, s0, 0.5), "lin"), (5, s0, "io"), (7, s1, "io"), (9, sx, "out3"),
                        (11, add(sx, pel=(0.008, 0, 0)), "lin"), (13, add(sx, pel=(0.004, 0, 0)), "lin"),
                        (16, mix(sx, s0, 0.75), "io"), (19, mix(s0, CR, 0.5), "io"), (23, CR, "io")]
    return M


# ====================================================================== andar (passos procedurais sobre a guarda)
def walk_extra(direction, n):
    stride = 0.22 if direction > 0 else 0.17
    lift = 0.075 if direction > 0 else 0.055
    def f(fr, P):
        ph = (fr - 1) / n
        out = dict(P); bob = 0.0
        for s, off in (("l", 0.0), ("r", 0.5)):
            o = off if direction > 0 else (0.5 - off)
            t = (ph + o) % 1.0; sw = 0.42; base = P["f" + s]
            if t < sw:
                u = t / sw; e = u * u * (3 - 2 * u)
                df = (-0.5 + e) * stride * direction
                du = lift * math.sin(math.pi * u) ** 1.2
                pitch = -20 * math.sin(math.pi * u) * direction
            else:
                u = (t - sw) / (1 - sw)
                df = (0.5 - u) * stride * direction; du = 0.0; pitch = 0.0
                bob += math.exp(-((u - 0.06) / 0.08) ** 2)
            out["f" + s] = (base[0] + df, base[1], base[2] + du)
            ft = P["ft" + s]; out["ft" + s] = (ft[0], ft[1] + pitch, ft[2])
        sway = math.sin(2 * math.pi * ph * 2)
        p = P["pel"]
        out["pel"] = (p[0], p[1] + 0.012 * math.sin(2 * math.pi * ph), p[2] - 0.018 * bob + 0.006 * sway)
        pr = P["pr"]; out["pr"] = (pr[0] + 3 * math.sin(2 * math.pi * ph), pr[1], pr[2] + 2 * math.sin(2 * math.pi * ph))
        for k in ("hl", "hr"):
            h = out[k]; out[k] = (h[0], h[1] + 0.010 * math.sin(2 * math.pi * ph), h[2] - 0.014 * bob + 0.005 * sway)
        ch = P["ch"]; out["ch"] = (ch[0] - 2 * math.sin(2 * math.pi * ph), ch[1] + 2 * bob, ch[2])
        return out
    return f


def key_extra(arm, act, keys):
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    n = int(act.frame_range[1])
    for bn in ("arpao", "pulso"):
        pb = arm.pose.bones[bn]
        for fr, v in keys.get(bn, [(1, 1.0), (n, 1.0)]):
            pb.scale = (v, v, v) if bn == "arpao" else (v, 1, 1)
            pb.keyframe_insert("scale", frame=fr, group=bn)


def fix_algas():
    """Algas da cintura estavam presas às canelas (calf): no chute os fiapos esticavam e soltavam do corpo.
    Passa o peso da canela para a coxa do mesmo lado e mistura 35% de bacia (segue coxa + bacia)."""
    o = bpy.data.objects["Algas"]
    if o.get("algas_v3") == 4: return
    G = {g.name: g for g in o.vertex_groups}
    for n in ("pelvis", "thigh_l", "thigh_r"):
        if n not in G: G[n] = o.vertex_groups.new(name=n)
    idx = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        w = {idx[g.group]: g.weight for g in v.groups}
        tot = sum(w.values()) or 1.0
        tl = w.get("thigh_l", 0) + w.get("calf_l", 0); tr = w.get("thigh_r", 0) + w.get("calf_r", 0)
        pe = w.get("pelvis", 0); sp = w.get("spine_01", 0)
        new = {"thigh_l": 0.65 * tl, "thigh_r": 0.65 * tr, "pelvis": pe + 0.35 * (tl + tr), "spine_01": sp}
        for n in ("calf_l", "calf_r"):
            if n in G: G[n].remove([v.index])
        for n, x in new.items():
            if n in G and x > 0: G[n].add([v.index], x / tot, "REPLACE")
    o["algas_v3"] = 4
    print("ALGAS repesadas")


LOOP_ACTS = {"idle", "crouch", "walk_fwd", "walk_back"}


def main():
    global RIG
    bpy.ops.wm.open_mainfile(filepath=SRC if not (ONLY and os.path.exists(OUTB)) else OUTB)
    arm = bpy.data.objects["Odrane"]
    for b in arm.data.bones: b.inherit_scale = "FULL"
    RIG = Rig(arm)
    fix_algas()
    M, EV, XK = moves()
    for name in [n for n in M if not ONLY or n in ONLY]:
        extra = walk_extra(+1, 30) if name == "walk_fwd" else walk_extra(-1, 32) if name == "walk_back" else None
        act = make_action(RIG, name, M[name], extra=extra, trim=1 if name in LOOP_ACTS else 0)
        for k in list(act.keys()): del act[k]
        if name in EV: act["evento"] = EV[name]
        if name == "getup": act["origem_de"] = "knockdown"
        key_extra(arm, act, XK.get(name, {}))
        yaws = [k[1]["pr"][0] + k[1]["ch"][0] for k in M[name] if "pr" in k[1]]
        print("ACT", name, tuple(act.frame_range), "giro do peito %.0f..%.0f" % (min(yaws), max(yaws)))
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=OUTB)
    print("SALVO", OUTB)


main()
