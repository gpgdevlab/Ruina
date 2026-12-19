"""Odrane — todas as 23 ações da luta arcade, poses-chave à mão com IK (reaproveita o sistema de poses do
morrowen_anim_sf.py: Rig/IK/make_action, só leitura) e passos procedurais para andar.
Lê out/odrane/o_geo.blend, grava out/odrane/o_anim.blend.
uso: /home/ruina/bvenv/bin/python odrane_anim.py -- [--only a,b]

Estilo do Odrane: pesado e firme, guarda de lado com o antebraço do ARPÃO (esquerdo, longe da câmera) apontado
para a frente e o punho direito recolhido junto ao peitoral; golpes de antebraço, cotovelo e ombro; pisadas.
Espaço do personagem: f = frente (+X na tela), l = esquerda do personagem (longe da câmera), u = cima.
Ossos extras: "arpao" (escala 0 = arpão disparado), "pulso" (escala X = força da bioluminescência, via driver).
"""
import sys, os, math
import bpy
from mathutils import Vector, Quaternion
sys.path.insert(0, "/home/ruina/work/scripts")
import morrowen_anim_sf as MA            # só leitura: Rig, make_action, add, mix
from morrowen_anim_sf import Rig, make_action, add, mix

OUT = "/home/ruina/work/out/odrane/"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = []
if "--only" in ARGS: ONLY = ARGS[ARGS.index("--only") + 1].split(",")


def P_(**kw):
    return kw


# ====================================================================== guarda base
ST = dict(
    pel=(0.0, 0.0, 0.895), pr=(28, 3, -2), ch=(12, 9, 0), hd=(-32, -8, 0),
    fl=(0.27, 0.20, 0.085), ftl=(-8, 0, 0), kl=(1, 0.25, 0), tol=0.0,
    fr=(-0.23, -0.18, 0.085), ftr=(42, 0, 0), kr=(0.8, -0.6, 0), tor=0.0,
    hl=(0.44, 0.12, 1.21), el=(-0.25, 0.55, -1.0),
    hr=(0.21, -0.07, 1.27), er=(-0.35, -0.55, -1.0),
    cvl=(0, 0, 0), cvr=(0, 0, 0), wl=(0, -10, 0), wr=(0, 0, 0), twl=0.0, twr=0.0, fist=1.0, claw=0.0,
    fistl=1.0, fistr=1.0, clawl=0.0, clawr=0.0,
)
# agachado de guarda
CR = dict(ST)
CR.update(pel=(-0.03, 0.0, 0.56), pr=(30, 18, -2), ch=(10, 18, 0), hd=(-34, -24, 0),
          fl=(0.36, 0.22, 0.085), ftl=(-10, 0, 0), kl=(1, 0.35, 0.2),
          fr=(-0.30, -0.22, 0.10), ftr=(40, 22, 0), kr=(0.9, -0.5, 0.0), tor=22.0,
          hl=(0.46, 0.12, 0.92), el=(-0.2, 0.6, -1.0), hr=(0.25, -0.05, 0.98), er=(-0.3, -0.6, -1.0))


def S(base, **kw):
    d = dict(base); d.update(kw); return d


def moves():
    M = {}; EV = {}; XKEYS = {}
    # ------------------------------------------------------------------ idle: respiração pesada do escafandro
    b1 = add(ST, pel=(0, 0, -0.016), ch=(0, 3, 0), hd=(0, 2, 1), hl=(0.0, 0, -0.018), hr=(0.0, 0, -0.022),
             cvl=(0, 0, -3), cvr=(0, 0, 3))
    b2 = add(ST, pel=(0.004, 0, -0.006), ch=(-1, -1, 0), hd=(1, -2, -1), hl=(0.01, 0, 0.006), hr=(0, 0, 0.004))
    M["idle"] = [(1, ST), (11, b1, "io"), (21, b2, "io"), (31, ST, "io")]
    # ------------------------------------------------------------------ crouch / crouch_down / crouch_block
    cb = add(CR, pel=(0, 0, -0.014), ch=(0, 3, 0), hl=(0, 0, -0.014), hr=(0, 0, -0.016), cvl=(0, 0, -2), cvr=(0, 0, 2))
    M["crouch"] = [(1, CR), (16, cb, "io"), (31, CR, "io")]
    M["crouch_down"] = [(1, mix(ST, CR, 0.40)), (3, mix(ST, CR, 0.85), "out"), (5, add(CR, pel=(0, 0, -0.03)), "out")]
    cbl = S(CR, pel=(-0.07, 0.0, 0.53), pr=(32, 14, -2), ch=(14, 26, 0), hd=(-34, -30, 0),
            hl=(0.32, 0.10, 1.10), el=(0.25, 0.7, -0.6), wl=(0, -40, 0), twl=-20.0,
            hr=(0.24, -0.04, 1.00), er=(0.1, -0.6, -1.0))
    M["crouch_block"] = [(1, mix(CR, cbl, 0.6), "out"), (3, add(cbl, pel=(-0.015, 0, -0.01)), "out"), (5, cbl, "io")]
    # ------------------------------------------------------------------ block em pé: antebraço do arpão de escudo
    bl = S(ST, pel=(-0.04, 0.0, 0.875), pr=(30, 6, -2), ch=(16, 12, 0), hd=(-36, -12, 0),
           hl=(0.30, 0.10, 1.52), el=(0.35, 0.75, -0.4), wl=(0, -40, 0), twl=-20.0,
           hr=(0.22, -0.05, 1.34), er=(0.0, -0.6, -1.0))
    M["block"] = [(1, mix(ST, bl, 0.6), "out"), (3, add(bl, pel=(-0.012, 0, -0.006)), "out"), (5, bl, "io")]
    # ------------------------------------------------------------------ jab / cross / kick_front / kick_round
    # (refeitos 17/12, rodada "golpes naturais": preparação, giro de quadril/ombro, peso e recolhida)
    M.update(golpes_odrane())
    # ------------------------------------------------------------------ hit_high / hit_low
    hh = S(ST, pel=(-0.10, 0.0, 0.89), pr=(24, -10, 4), ch=(14, -14, 6), hd=(-26, -24, 8),
           hl=(0.30, 0.22, 1.30), el=(-0.4, 0.7, -0.3), hr=(0.06, -0.18, 1.42), er=(-0.5, -0.6, -0.2),
           fl=(0.24, 0.20, 0.085))
    M["hit_high"] = [(1, ST), (3, hh, "out3"), (6, add(hh, pel=(-0.01, 0, 0)), "lin"), (10, mix(hh, ST, 0.5), "io"), (13, ST, "io")]
    hl_ = S(ST, pel=(-0.08, 0.0, 0.84), pr=(30, 18, 0), ch=(14, 26, 0), hd=(-30, -10, 0),
            hl=(0.24, 0.14, 1.02), el=(-0.3, 0.6, -1.0), hr=(0.20, -0.04, 1.00), er=(-0.3, -0.6, -1.0),
            fl=(0.25, 0.20, 0.085))
    M["hit_low"] = [(1, ST), (3, hl_, "out3"), (6, add(hl_, pel=(-0.01, 0, 0)), "lin"), (10, mix(hl_, ST, 0.5), "io"), (13, ST, "io")]
    # ------------------------------------------------------------------ knockdown: cambaleia e cai de costas (tanque bate no chão)
    kd1 = S(hh, pel=(-0.20, 0.0, 0.86), pr=(20, -18, 6), ch=(10, -18, 8), hd=(-24, -26, 8),
            fl=(0.10, 0.20, 0.16), kl=(1, 0.2, 0.3), fr=(-0.30, -0.18, 0.085),
            hl=(0.24, 0.40, 1.42), el=(-0.6, 0.5, 0.2), hr=(-0.10, -0.40, 1.46), er=(-0.6, -0.5, 0.2))
    kd2 = S(kd1, pel=(-0.42, 0.0, 0.58), pr=(14, -40, 6), ch=(6, -14, 6), hd=(-20, -10, 4),
            fl=(0.05, 0.22, 0.30), kl=(1, 0.2, 0.6), ftl=(-8, -30, 0), fr=(-0.36, -0.20, 0.10), kr=(1, -0.4, 0.4),
            hl=(-0.10, 0.48, 1.10), el=(-0.4, 0.6, 0.6), hr=(-0.50, -0.44, 0.92), er=(-0.4, -0.6, 0.6))
    kd3 = S(kd2, pel=(-0.70, 0.0, 0.25), pr=(10, -78, 4), ch=(4, -8, 2), hd=(-16, 8, 0),
            fl=(-0.20, 0.24, 0.44), kl=(0.6, 0.2, 1.0), ftl=(-8, -50, 0), fr=(-0.32, -0.22, 0.20), kr=(0.4, -0.4, 1.0),
            hl=(-0.80, 0.52, 0.48), el=(0.2, 0.6, 1.0), hr=(-0.96, -0.50, 0.40), er=(0.2, -0.6, 1.0))
    kd4 = S(kd3, pel=(-0.80, 0.0, 0.20), pr=(6, -92, 2), ch=(2, -4, 0), hd=(-10, 14, 0),
            fl=(-0.12, 0.26, 0.22), kl=(0.3, 0.3, 1.0), ftl=(-10, -30, 0), fr=(-0.34, -0.26, 0.10), kr=(0.3, -0.4, 1.0),
            hl=(-1.05, 0.58, 0.20), el=(0.2, 0.6, 1.0), hr=(-1.18, -0.56, 0.18), er=(0.2, -0.6, 1.0))
    kd5 = add(kd4, pel=(0, 0, 0.03), pr=(0, 4, 0), fl=(0, 0, 0.04), hl=(0, 0, 0.03), hr=(0, 0, 0.03))
    M["knockdown"] = [(1, ST), (3, hh, "out3"), (8, kd1, "io"), (14, kd2, "in"), (19, kd3, "in"), (22, kd4, "in"),
                      (25, kd5, "out"), (29, kd4, "in"), (33, kd4, "lin")]
    # ------------------------------------------------------------------ getup: rola para o lado, apoia no joelho e se ergue
    g1 = S(kd4, pel=(-0.78, 0.0, 0.26), pr=(-30, -70, 30), ch=(-10, 10, 10), hd=(-6, 0, 0),
           fl=(-0.30, 0.30, 0.20), kl=(0.5, 0.6, 0.6), fr=(-0.56, -0.30, 0.12),
           hl=(-0.60, 0.50, 0.12), el=(0.2, 0.7, 0.6), hr=(-0.90, -0.40, 0.30))
    g2 = S(ST, pel=(-0.70, 0.0, 0.42), pr=(20, 50, 0), ch=(10, 20, 0), hd=(-30, -30, 0),
           fl=(-0.46, 0.20, 0.085), ftl=(-8, 0, 0), kl=(1, 0.3, 0.3),
           fr=(-0.95, -0.18, 0.14), ftr=(30, 40, 0), kr=(0.3, -0.3, -1.0), tor=40.0,
           hl=(-0.40, 0.30, 0.10), el=(-0.6, 0.6, 0.6), fistl=0.2, clawl=1.0, hr=(-0.38, -0.12, 0.60), er=(-0.3, -0.6, -1.0))
    g3 = S(g2, pel=(-0.70, 0.0, 0.62), pr=(24, 28, 0), ch=(12, 16, 0), hd=(-32, -16, 0),
           fr=(-0.88, -0.18, 0.09), ftr=(36, 10, 0), kr=(0.9, -0.5, 0.0), tor=10.0,
           hl=(-0.22, 0.20, 0.72), el=(-0.4, 0.6, -0.8), fistl=1.0, clawl=0.0, hr=(-0.48, -0.10, 0.98))
    end = add(ST, pel=(-0.72, 0, 0), fl=(-0.72, 0, 0), fr=(-0.72, 0, 0), hl=(-0.72, 0, 0), hr=(-0.72, 0, 0))
    M["getup"] = [(1, kd4), (6, g1, "io"), (13, g2, "io"), (20, g3, "io"), (26, mix(g3, end, 0.7), "io"), (31, end, "io")]
    # ------------------------------------------------------------------ crouch_punch: estocada baixa do antebraço do arpão
    cp0 = add(CR, hl=(-0.06, 0, 0.0), ch=(-4, 0, 0))
    cp1 = S(CR, pel=(0.05, 0.0, 0.55), pr=(34, 18, -2), ch=(18, 18, -2), hd=(-40, -22, 0),
            hl=(0.94, 0.12, 0.92), el=(-0.1, 0.6, -0.8), twl=-25.0, hr=(0.20, -0.07, 0.98))
    M["crouch_punch"] = [(1, CR), (3, cp0, "out"), (5, mix(cp0, cp1, 0.5), "lin"), (7, cp1, "out3"),
                         (9, add(cp1, hl=(0.015, 0, 0)), "lin"), (11, mix(cp1, CR, 0.45), "io"), (15, CR, "io")]
    # ------------------------------------------------------------------ crouch_kick: varredura com a bota de trás (perto)
    sw0 = S(CR, pel=(-0.02, 0.0, 0.46), pr=(40, 14, 4), ch=(4, 10, 2), hd=(-40, -16, 0),
            hl=(0.52, 0.30, 0.10), el=(-0.6, 0.7, 0.2), fistl=0.3, clawl=0.8, hr=(0.22, -0.10, 0.82),
            fr=(-0.34, -0.36, 0.11), kr=(0.6, -0.8, 0.2), ftr=(50, 10, 0))
    sw1 = S(sw0, pel=(0.02, 0.0, 0.44), pr=(36, 16, 6), ch=(-4, 10, 2), hd=(-34, -16, 0), fr=(0.05, -0.62, 0.11), ftr=(-10, 20, -20), kr=(0.3, -1.0, 0.4))
    sw2 = S(sw1, pel=(0.06, 0.0, 0.40), pr=(46, 18, 8), ch=(-6, 12, 4), hd=(-38, -18, 0), fr=(1.08, -0.28, 0.10), ftr=(-20, 40, -25),
            kr=(0.0, -0.4, 1.0), hr=(0.36, -0.20, 0.70))
    sw3 = add(sw2, fr=(0.0, 0.10, 0.0), ftr=(10, 0, 0))
    M["crouch_kick"] = [(1, CR), (3, sw0, "out"), (5, mix(sw0, sw1, 0.5), "lin"), (7, sw1, "in"), (9, mix(sw1, sw2, 0.5), "lin"), (11, sw2, "out"), (13, sw3, "lin"),
                        (17, mix(sw3, sw0, 0.6), "io"), (20, mix(sw0, CR, 0.6), "io"), (23, CR, "io")]
    # ------------------------------------------------------------------ jump (raiz parada; o jogo faz a parábola)
    up = S(ST, pel=(0.0, 0.0, 1.07), pr=(26, -2, 0), ch=(10, 2, 0), hd=(-30, -2, 0),
           fl=(0.10, 0.18, 0.20), ftl=(-8, 40, 0), kl=(1, 0.2, 0), fr=(-0.10, -0.16, 0.19), ftr=(30, 45, 0), kr=(1, -0.4, 0),
           hl=(0.36, 0.22, 1.54), el=(-0.3, 0.6, -0.6), hr=(0.10, -0.24, 1.58), er=(-0.3, -0.6, -0.6))
    tuck = S(up, pel=(0.0, 0.0, 0.93), pr=(26, 20, 0), ch=(10, 22, 0), hd=(-30, -26, 0),
             fl=(0.22, 0.18, 0.50), ftl=(-8, 20, 0), kl=(1, 0.2, 0.6), fr=(0.02, -0.18, 0.44), ftr=(30, 26, 0), kr=(1, -0.3, 0.6),
             hl=(0.48, 0.14, 1.20), el=(-0.2, 0.6, -1.0), hr=(0.26, -0.10, 1.18), er=(-0.2, -0.6, -1.0))
    land = S(tuck, pr=(26, 8, 0), ch=(10, 10, 0), hd=(-30, -10, 0),
             fl=(0.22, 0.20, 0.16), ftl=(-8, 18, 0), kl=(1, 0.2, 0.1), fr=(-0.16, -0.18, 0.14), ftr=(36, 20, 0), kr=(1, -0.4, 0.1),
             hl=(0.46, 0.30, 1.32), el=(-0.3, 0.7, -0.6), hr=(0.18, -0.30, 1.30), er=(-0.3, -0.7, -0.6))
    M["jump"] = [(1, up), (5, mix(up, tuck, 0.55), "out"), (9, tuck, "out"), (17, add(tuck, fl=(0, 0, 0.02), fr=(0, 0, 0.02)), "io"),
                 (23, mix(tuck, land, 0.6), "io"), (27, land, "out"), (29, land, "lin")]
    # ------------------------------------------------------------------ jump_kick: calcanhar da bota da frente para baixo/frente
    jk0 = S(tuck, fl=(0.26, 0.16, 0.62), kl=(1, 0.0, 0.8))
    jk1 = S(tuck, pr=(34, -10, -4), ch=(8, 8, 0), hd=(-34, -2, 0),
            fl=(0.92, 0.16, 0.36), ftl=(-8, -30, 0), kl=(0.2, 0.2, 1.0),
            fr=(-0.06, -0.18, 0.52), kr=(1, -0.3, 0.5),
            hl=(0.32, 0.30, 1.30), el=(-0.4, 0.7, -0.6), hr=(0.02, -0.30, 1.24))
    M["jump_kick"] = [(1, tuck), (3, jk0, "out"), (5, mix(jk0, jk1, 0.5), "lin"), (7, jk1, "out3"),
                      (11, add(jk1, fl=(0.01, 0, -0.01)), "lin"), (15, add(jk1, fl=(0.0, 0, -0.01)), "lin")]
    # ------------------------------------------------------------------ jump_punch: marretada do antebraço para baixo/frente
    jp0 = S(tuck, hl=(0.22, 0.20, 1.52), el=(-0.6, 0.6, 0.4), ch=(6, 10, 0))
    jp1 = S(tuck, pr=(30, 28, -2), ch=(16, 26, -4), hd=(-36, -24, 0),
            hl=(0.86, 0.12, 0.80), el=(-0.2, 0.7, -0.3), twl=-25.0, hr=(0.18, -0.20, 1.20))
    M["jump_punch"] = [(1, tuck), (3, jp0, "out"), (5, mix(jp0, jp1, 0.5), "lin"), (7, jp1, "out3"), (9, add(jp1, hl=(0.01, 0, -0.01)), "lin"),
                       (11, add(jp1, hl=(0.0, 0, -0.01)), "lin")]
    # ------------------------------------------------------------------ special: Arpão das Profundezas
    a0 = S(ST, pel=(-0.04, 0.0, 0.86), pr=(34, 8, -2), ch=(14, 8, 0), hd=(-40, -6, 0),
           hl=(0.30, 0.14, 1.12), el=(-0.6, 0.6, -0.4), hr=(0.34, -0.02, 1.08), er=(-0.4, -0.6, -1.0),
           fl=(0.30, 0.21, 0.085), fr=(-0.28, -0.18, 0.085))
    aim = S(a0, pel=(0.0, 0.0, 0.85), pr=(38, 8, -2), ch=(16, 6, 0), hd=(-46, -4, 0),
            hl=(0.80, 0.13, 1.28), el=(-0.1, 0.5, -1.0), twl=-15.0, wl=(0, -10, 0),
            hr=(0.56, 0.02, 1.20), er=(-0.2, -0.6, -1.0), fistr=0.0, clawr=1.0)
    fire = S(aim, pel=(-0.08, 0.0, 0.86), pr=(34, 2, -2), ch=(10, -4, 0), hd=(-42, -6, 0),
             hl=(0.70, 0.15, 1.38), el=(-0.2, 0.6, -0.8), hr=(0.40, -0.02, 1.24))
    reel = S(fire, pel=(-0.06, 0.0, 0.86), pr=(32, 6, -2), ch=(12, 6, 0),
             hl=(0.62, 0.14, 1.24), hr=(0.30, -0.08, 1.16), fistr=1.0, clawr=0.0, er=(-0.4, -0.6, -1.0))
    tug = S(reel, pel=(-0.12, 0.0, 0.86), pr=(28, -2, -2), ch=(8, -6, 0), hd=(-38, -8, 0),
            hl=(0.34, 0.15, 1.20), el=(-0.5, 0.6, -0.6), hr=(0.04, -0.12, 1.18), fr=(-0.32, -0.18, 0.085))
    M["special"] = [(1, ST), (5, a0, "io"), (11, aim, "out"), (15, add(aim, hl=(0.005, 0, 0)), "lin"),
                    (17, fire, "out3"), (21, add(fire, hl=(-0.03, 0, -0.04)), "out"), (25, reel, "io"),
                    (30, tug, "in"), (34, mix(tug, ST, 0.6), "io"), (37, ST, "io")]
    EV["special"] = {"lancar": (17 - 1) // 2}
    XKEYS["special"] = {"arpao": [(1, 1.0), (16, 1.0), (17, 0.0), (29, 0.0), (30, 1.0)],
                        "pulso": [(1, 1.0), (6, 1.0), (14, 2.4), (17, 3.0), (20, 1.4), (26, 1.0)]}
    # ------------------------------------------------------------------ victory: crava o arpão no chão, vigias pulsam
    v1 = S(ST, pel=(0.0, 0.0, 0.84), pr=(30, 14, -2), ch=(12, 14, 0), hd=(-36, -10, 0),
           hl=(0.36, 0.16, 1.62), el=(-0.5, 0.6, 0.4), twl=-90.0, wl=(0, 40, 0), hr=(0.18, -0.08, 1.24))
    v2 = S(ST, pel=(0.04, 0.0, 0.50), pr=(30, 30, -2), ch=(10, 26, 0), hd=(-36, -24, 0),
           fl=(0.34, 0.22, 0.085), kl=(1, 0.3, 0.3), fr=(-0.34, -0.20, 0.12), ftr=(30, 60, 0), kr=(0.3, -0.3, -1.0), tor=50.0,
           hl=(0.52, 0.16, 0.22), el=(-0.6, 0.6, 0.6), twl=-90.0, wl=(0, 50, 0),
           hr=(0.28, -0.10, 0.86), er=(-0.3, -0.6, -1.0))
    v3 = S(v2, pel=(0.02, 0.0, 0.60), pr=(26, 8, -2), ch=(18, -6, 0), hd=(-42, -10, 4),
           hr=(0.10, -0.28, 1.02), er=(-0.6, -0.6, -0.4))
    v4 = S(v3, ch=(20, -12, 0), hd=(-44, -16, 6))
    M["victory"] = [(1, ST), (6, v1, "io"), (11, v2, "in3"), (14, add(v2, pel=(0, 0, -0.02)), "out"), (22, v3, "io"),
                    (30, v4, "io"), (41, v3, "io")]
    XKEYS["victory"] = {"pulso": [(1, 1.0), (11, 1.0), (13, 3.0), (18, 1.0), (24, 2.6), (29, 1.0), (35, 2.6), (41, 1.2)]}
    # ------------------------------------------------------------------ intro: emerge curvado, escorre água (sacode), arma o arpão
    i0 = S(CR, pel=(-0.02, 0.0, 0.62), pr=(26, 34, 0), ch=(4, 40, 0), hd=(-30, 30, 0),
           hl=(0.20, 0.26, 0.62), el=(-0.6, 0.6, 0.2), hr=(0.10, -0.24, 0.62), er=(-0.6, -0.6, 0.2),
           fl=(0.18, 0.20, 0.085), fr=(-0.18, -0.18, 0.085), tor=0.0, ftr=(40, 0, 0))
    i1 = S(ST, pel=(-0.02, 0.0, 0.89), pr=(26, 2, 0), ch=(8, -4, 0), hd=(-30, -10, 18),
           hl=(0.22, 0.30, 1.02), el=(-0.6, 0.6, -0.2), hr=(0.08, -0.30, 1.02), er=(-0.6, -0.6, -0.2),
           fl=(0.18, 0.20, 0.085), fr=(-0.18, -0.18, 0.085))
    i2 = S(i1, hd=(-30, -10, -18), ch=(8, -4, -4))
    i3 = S(ST, hl=(0.46, 0.12, 1.42), el=(-0.3, 0.6, -0.6), twl=-20.0, hr=(0.30, -0.04, 1.36), fistr=0.0, clawr=1.0,
           ch=(16, 4, 0))
    M["intro"] = [(1, i0), (5, add(i0, pel=(0, 0, 0.01)), "io"), (12, i1, "io"), (16, i2, "io"), (20, i1, "io"),
                  (23, i2, "io"), (27, i3, "io"), (33, ST, "io")]
    XKEYS["intro"] = {"pulso": [(1, 0.3), (8, 0.3), (14, 1.0), (27, 2.2), (33, 1.0)]}
    return M, EV, XKEYS


# ====================================================================== golpes base (rodada "golpes naturais", 17/12)
def golpes_odrane():
    """Guarda canhota-de-perto: pé/mão ESQUERDOS (longe da câmera) à frente, punho direito no peitoral.
    yaw+ = peito para a câmera (ombro direito para trás). Odrane é pesado: preparação visível, recolhida mais lenta,
    pisadas (passo de ajuste do pé de trás nos chutes)."""
    M = {}
    # ------------------------------------------------ JAB: estocada do antebraço do arpão, pé da frente desliza
    ja = add(ST, pel=(-0.025, 0.0, -0.012), pr=(-2, 2, 0), ch=(-3, 3, 0), hl=(-0.07, 0.0, 0.03), hr=(0, 0, 0.04))
    js = S(ST, pel=(0.08, 0.0, 0.88), pr=(36, 6, -2), ch=(20, 12, -2), hd=(-52, -12, 0),
           hl=(0.82, 0.08, 1.42), el=(0.0, 0.5, -1.0), twl=-50.0, wl=(0, -5, 0),
           hr=(0.22, -0.07, 1.40), er=(-0.3, -0.6, -1.0),
           fl=(0.35, 0.20, 0.085), kl=(1, 0.25, 0.1),
           fr=(-0.20, -0.18, 0.105), ftr=(42, 12, 0), tor=12.0, kr=(0.9, -0.5, 0.1))
    jr = add(mix(js, ST, 0.55), hl=(-0.04, 0, -0.03))
    # rodada "corpo normal" (17/12): quadros de passagem entre preparação e impacto, chaves nos quadros ímpares
    M["jab"] = [(1, ST), (3, ja, "io"), (5, mix(ja, js, 0.5), "lin"), (7, js, "out3"), (9, add(js, hl=(0.015, 0, -0.005)), "lin"),
                (13, jr, "io"), (19, ST, "io")]
    # ------------------------------------------------ CROSS: direto de direita, quadril e ombro giram ~45 graus
    cl = S(ST, pel=(-0.05, 0.0, 0.875), pr=(36, 4, -2), ch=(18, 10, 0), hd=(-46, -8, 0),
           hr=(0.10, -0.13, 1.44), er=(-0.3, -0.6, -1.0), twr=0.0,
           hl=(0.44, 0.10, 1.34), el=(-0.2, 0.55, -1.0),
           fr=(-0.25, -0.18, 0.085), ftr=(42, 0, 0), kr=(0.8, -0.7, 0.0))
    cd = S(ST, pel=(0.13, 0.0, 0.86), pr=(2, 10, -4), ch=(0, 18, -2), hd=(-8, -16, 0),
           hr=(0.80, -0.14, 1.39), er=(0.0, -0.6, -1.0), twr=-40.0,
           hl=(0.30, 0.04, 1.44), el=(-0.4, 0.5, -0.9),
           fl=(0.30, 0.20, 0.085), kl=(1, 0.2, 0.2),
           fr=(-0.19, -0.16, 0.15), ftr=(12, 42, 0), tor=42.0, kr=(1.0, -0.05, 0.3))
    M["cross"] = [(1, ST), (5, cl, "io"), (7, cl, "lin"), (9, mix(cl, cd, 0.5), "lin"), (11, cd, "out3"), (13, add(cd, hr=(0.015, 0, -0.005)), "lin"),
                  (16, mix(cd, ST, 0.45), "io"), (20, mix(cd, ST, 0.85), "io"), (25, ST, "io")]
    # ------------------------------------------------ KICK_FRONT: pisão frontal (bota da frente), passo de ajuste
    kw = S(ST, pel=(-0.02, 0.0, 0.88), pr=(30, 6, -2), ch=(14, 10, 0),
           fr=(-0.09, -0.17, 0.11), ftr=(36, 10, 0), kr=(0.9, -0.5, 0.2),
           hl=(0.42, 0.14, 1.26), hr=(0.20, -0.09, 1.30))
    kp = S(kw, pel=(-0.03, 0.0, 0.90), fr=(-0.07, -0.17, 0.085), ftr=(34, 0, 0), kr=(0.8, -0.6, 0.0),
           fl=(0.28, 0.20, 0.13), ftl=(-8, 10, 0), tol=10.0)
    kc = S(kp, pel=(-0.04, 0.0, 0.93), pr=(30, -6, -4), ch=(12, 6, 0), hd=(-34, 0, 0),
           fl=(0.26, 0.19, 0.56), ftl=(-8, -20, 0), kl=(1.0, 0.1, 0.7), tol=0.0,
           hl=(0.40, 0.18, 1.30), el=(-0.3, 0.6, -0.8), hr=(0.12, -0.16, 1.28))
    kx = S(kc, pel=(0.05, 0.0, 0.92), pr=(30, -18, -6), ch=(8, 4, 0), hd=(-30, 12, 0),
           fl=(0.92, 0.17, 0.80), ftl=(-6, -62, 0), kl=(0.2, 0.15, 1.0),
           hl=(0.36, 0.24, 1.24), el=(-0.5, 0.6, -0.5), hr=(-0.04, -0.24, 1.18), er=(-0.4, -0.6, -0.6))
    kl_ = S(ST, pel=(0.02, 0.0, 0.88), fl=(0.31, 0.20, 0.085), fr=(-0.10, -0.17, 0.085), ftr=(38, 0, 0))
    M["kick_front"] = [(1, ST), (3, kw, "io"), (5, kp, "out"), (9, kc, "out"), (11, mix(kc, kx, 0.5), "lin"), (13, kx, "out3"),
                       (16, add(kx, fl=(0.02, 0, 0.005)), "lin"), (20, kc, "io"), (24, kl_, "in"),
                       (29, ST, "io")]
    # ------------------------------------------------ KICK_ROUND: chute circular alto da bota da frente
    # passo de ajuste, joelho sobe de lado, pé de apoio gira (calcanhar ao alvo), tronco tomba para trás
    co = S(ST, pel=(-0.03, 0.0, 0.86), pr=(34, 8, -2), ch=(14, 12, 0), hd=(-40, -10, 0),
           fr=(-0.10, -0.17, 0.10), ftr=(50, 6, 0), kr=(0.9, -0.5, 0.3),
           hl=(0.38, 0.16, 1.28), hr=(0.20, -0.10, 1.30))
    cp = S(co, pel=(-0.06, 0.0, 0.88), fr=(-0.08, -0.17, 0.085), ftr=(60, 0, 0), kr=(0.9, -0.5, 0.1),
           fl=(0.24, 0.20, 0.13), ftl=(-12, 12, 0), tol=12.0)
    ck = S(cp, pel=(-0.06, 0.0, 0.92), pr=(56, -4, 6), ch=(4, 4, 0), hd=(-50, -6, 0),
           fl=(0.20, 0.36, 0.76), ftl=(-40, 10, 40), kl=(0.6, 0.6, 0.6), tol=0.0,
           ftr=(90, 0, 0), kr=(1, -0.5, 0.0),
           hl=(0.30, 0.24, 1.32), el=(-0.4, 0.6, -0.5), hr=(0.18, -0.24, 1.36))
    rx = S(ck, pel=(0.00, 0.0, 0.915), pr=(64, -8, 20), ch=(-8, -6, 0), hd=(-40, 24, 0),
           fl=(0.88, 0.10, 1.26), ftl=(-60, 0, 70), kl=(0.0, 0.6, 0.8),
           ftr=(125, 0, 0), kr=(1, -0.6, 0.1),
           hl=(-0.34, 0.34, 1.16), el=(-0.6, 0.6, 0.0), hr=(-0.02, -0.20, 1.46), er=(-0.3, -0.6, -0.6))
    th = S(rx, pr=(70, -6, 16), ch=(-4, -2, 0), fl=(0.66, -0.20, 1.10), ftr=(135, 0, 0), hl=(-0.26, 0.32, 1.16))
    rc = S(ck, pel=(-0.04, 0.0, 0.92), fl=(0.24, 0.14, 0.68), ftr=(95, 0, 0))
    M["kick_round"] = [(1, ST), (4, co, "out"), (7, cp, "io"), (9, mix(cp, ck, 0.6), "out"), (11, ck, "lin"), (13, mix(ck, rx, 0.5), "lin"), (15, rx, "out3"),
                       (17, add(rx, fl=(0.01, -0.06, -0.02)), "lin"), (19, th, "io"), (23, rc, "io"),
                       (28, mix(rc, ST, 0.6), "io"), (33, ST, "io")]
    return M


# ====================================================================== andar (passos procedurais sobre a guarda)
def walk_extra(direction, n):
    """direction +1 = frente, -1 = trás. Cada pé: apoio desliza (o jogo move o corpo), balanço levanta e pisa."""
    stride = 0.20 if direction > 0 else 0.16
    lift = 0.075 if direction > 0 else 0.055
    def f(fr, P):
        ph = (fr - 1) / n
        out = dict(P)
        bob = 0.0
        for s, off in (("l", 0.0), ("r", 0.5)):
            # o pé que anda primeiro: frente -> pé da frente (l); trás -> pé de trás (r)
            o = off if direction > 0 else (0.5 - off)
            t = (ph + o) % 1.0
            sw = 0.42
            base = P["f" + s]
            if t < sw:                      # balanço
                u = t / sw; e = u * u * (3 - 2 * u)
                df = (-0.5 + e) * stride * direction
                du = lift * math.sin(math.pi * u) ** 1.2
                pitch = -20 * math.sin(math.pi * u) * direction
            else:                           # apoio
                u = (t - sw) / (1 - sw)
                df = (0.5 - u) * stride * direction
                du = 0.0; pitch = 0.0
                bob += math.exp(-((u - 0.06) / 0.08) ** 2)   # impacto da pisada
            out["f" + s] = (base[0] + df, base[1], base[2] + du)
            ft = P["ft" + s]; out["ft" + s] = (ft[0], ft[1] + pitch, ft[2])
        sway = math.sin(2 * math.pi * ph * 2)
        p = P["pel"]
        out["pel"] = (p[0], p[1] + 0.012 * math.sin(2 * math.pi * ph), p[2] - 0.018 * bob + 0.006 * sway)
        pr = P["pr"]; out["pr"] = (pr[0] + 3 * math.sin(2 * math.pi * ph), pr[1], pr[2] + 3 * math.sin(2 * math.pi * ph))
        for k in ("hl", "hr"):
            h = out[k]; out[k] = (h[0], h[1] + 0.012 * math.sin(2 * math.pi * ph), h[2] - 0.016 * bob + 0.006 * sway)
        ch = P["ch"]; out["ch"] = (ch[0] - 2 * math.sin(2 * math.pi * ph), ch[1] + 2 * bob, ch[2])
        return out
    return f


# ====================================================================== drivers / ossos extras
def add_pulse_bone(arm):
    if "pulso" in arm.data.bones: return
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects: o.select_set(o is arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones.new("pulso"); eb.head = (0, 0.3, 0.0); eb.tail = (0, 0.3, 0.1)
    eb.parent = arm.data.edit_bones["pelvis"]; eb.use_deform = False
    bpy.ops.object.mode_set(mode="OBJECT")


def add_drivers(arm):
    for mn, base in (("odr_ferro", 1.0), ("odr_vigia", 1.0)):
        m = bpy.data.materials[mn]; b = m.node_tree.nodes["Principled BSDF"]
        sock = b.inputs["Emission Strength"]
        try: sock.driver_remove("default_value")
        except Exception: pass
        fc = sock.driver_add("default_value"); dr = fc.driver; dr.type = "SCRIPTED"
        v = dr.variables.new(); v.name = "p"; v.type = "TRANSFORMS"
        v.targets[0].id = arm; v.targets[0].bone_target = "pulso"
        v.targets[0].transform_type = "SCALE_X"; v.targets[0].transform_space = "LOCAL_SPACE"
        dr.expression = "p * %.2f" % base


def key_extra(arm, act, keys):
    """escala (uniforme) de ossos extras; todos os quadros da action ganham valor (constante se não especificado)."""
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    n = int(act.frame_range[1])
    for bn in ("arpao", "pulso"):
        pb = arm.pose.bones[bn]
        ks = keys.get(bn, [(1, 1.0), (n, 1.0)])
        for fr, v in ks:
            pb.scale = (v, v, v) if bn == "arpao" else (v, 1, 1)
            pb.keyframe_insert("scale", frame=fr, group=bn)
        # interpolação constante para o arpão (some de uma vez)
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    cb = action_get_channelbag_for_slot(act, act.slots[0])
    for c in cb.fcurves:
        if 'pose.bones["arpao"].scale' in c.data_path:
            for kp in c.keyframe_points: kp.interpolation = "CONSTANT"


LOOP_ACTS = {"idle", "crouch", "walk_fwd", "walk_back"}


def main():
    path = OUT + "o_anim.blend"
    src = path if (ONLY and os.path.exists(path)) else OUT + "o_geo.blend"
    bpy.ops.wm.open_mainfile(filepath=src)
    arm = bpy.data.objects["Odrane"]
    add_pulse_bone(arm)
    add_drivers(arm)
    rig = Rig(arm)
    M, EV, XK = moves()
    M["walk_fwd"] = [(1, ST), (31, ST)]
    M["walk_back"] = [(1, ST), (33, ST)]
    todo = [n for n in M if not ONLY or n in ONLY]
    for name in todo:
        extra = None
        if name == "walk_fwd": extra = walk_extra(+1, 30)
        if name == "walk_back": extra = walk_extra(-1, 32)
        act = make_action(rig, name, M[name], extra=extra, trim=1 if name in LOOP_ACTS else 0)
        for k in list(act.keys()): del act[k]
        if name in EV: act["evento"] = EV[name]
        if name == "getup": act["origem_de"] = "knockdown"
        key_extra(arm, act, XK.get(name, {}))
        print("ACT", name, tuple(act.frame_range))
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("SALVO", path, sorted(a.name for a in bpy.data.actions))


main()
