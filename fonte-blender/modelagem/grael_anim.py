"""GRAEL — todas as 23 ações (luta lenta, pesada, alcance longo, guarda baixa balançando).

uso: /home/ruina/bvenv/bin/python grael_anim.py -- [--only a,b]
Abre out/grael/g_geo.blend (ou g_final.blend se existir e --only for dado), cria as actions e salva
out/grael/g_final.blend (atômico).

Poses-chave em espaço do personagem (f = frente/+X da tela, l = lado esquerdo = LONGE da câmera, u = cima), com
o sistema de IK de dois ossos do morrowen_anim_sf (importado, só leitura). Regra de câmera: golpes com braço/perna
ESQUERDA (longe), o peito abre para a câmera (yaw+). Correntes: ossos chain_<l|r>_1..5 simulados (verlet) a partir
do movimento do antebraço em cada ação; parâmetro de pose "coil" (1 = ponta dobrada em feixe, 0 = desenrolada até o
chão). knockdown/getup: redirecionados do Morrowen (rotações de mundo por osso, bacia escalada).
"""
import sys, os, math, json
import bpy
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.anim_utils import action_get_channelbag_for_slot
sys.path.insert(0, "/home/ruina/work/scripts")
NO_MAIN = True
import morrowen_anim_sf as MA
from morrowen_anim_sf import W, C, rot, Rig, expand, sample, mix, add, FIST, CLAW

OUT = "/home/ruina/work/out/grael/"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = []
if "--only" in ARGS: ONLY = [x for x in ARGS[ARGS.index("--only") + 1].split(",") if x]
G = json.load(open(OUT + "gear.json"))
CH_LEN, CH_N = G["ch_len"], G["ch_n"]
ANK = 0.075

# =============================================================== poses base
ST = dict(pel=(0.0, 0.0, 1.005), pr=(14, 4, 0), ch=(8, 14, -2), hd=(-2, -9, 0),
          fr=(0.25, -0.17, ANK), ftr=(10, 0, 0), kr=(1, -0.15, 0.0), tor=0.0,
          fl=(-0.25, 0.19, ANK), ftl=(-22, 0, 0), kl=(1, 0.35, 0.0), tol=0.0,
          hl=(0.31, 0.12, 1.12), el=(-0.3, 0.7, -1.0), hr=(0.35, -0.13, 1.10), er=(-0.3, -0.7, -1.0),
          cvl=(0, 0, 0), cvr=(0, 0, 0), wl=(0, 0, 0), wr=(0, 0, 0), twl=0.0, twr=0.0,
          fist=0.9, claw=0.0, coil=1.0)

CR = dict(ST)
CR.update(pel=(0.0, 0.0, 0.565), pr=(14, 22, 3), ch=(10, 22, 0), hd=(-2, -22, 0),
          fr=(0.31, -0.24, ANK), ftr=(10, 0, 0), kr=(1, -0.35, 0.35),
          fl=(-0.33, 0.26, 0.10), ftl=(-22, 32, 0), kl=(0.8, 0.45, -0.3), tol=32.0,
          hl=(0.44, 0.10, 0.80), el=(-0.3, 0.7, -1.0), hr=(0.42, -0.15, 0.75), er=(-0.3, -0.7, -1.0))


def moves():
    M = {}
    # ---------------------------------------------------------------- idle: balanço lento de pêndulo
    A = add(ST, pel=(0, -0.020, 0.004), pr=(0, 0, 2.5), ch=(0, 0, -3.5), hd=(0, 0, 2),
            hl=(0.015, -0.03, 0.012), hr=(-0.005, -0.035, -0.006))
    B = add(ST, pel=(0, 0.020, 0.004), pr=(0, 0, -2.5), ch=(0, 0, 3.5), hd=(0, 0, -2),
            hl=(-0.01, 0.035, -0.008), hr=(0.012, 0.03, 0.01))
    mid = add(ST, pel=(0.006, 0, -0.016), ch=(0, 2.5, 0), hd=(0, -1.5, 0), hl=(0.01, 0, -0.02), hr=(0.01, 0, -0.02))
    M["idle"] = [(1, A), (10, mid, "io"), (19, B, "io"), (28, mid, "io"), (37, A, "io")]
    # ================================================================ golpes base (rodada "golpes naturais", 17/12)
    # Gigante pesado: preparação longa e larga, explosão curta, recolhida lenta. Jab com a mão de PERTO (lado do pé
    # da frente, yaw cai = ombro direito à frente), direto com a de LONGE (quadril+ombro giram à frente, peito abre
    # para a câmera), chutes com a perna de trás (longe). Alvo alto do gigante: rosto do oponente ~1.40 m.
    # ---------------------------------------------------------------- jab: mão de perto, o pé da frente desliza
    ja = add(ST, pel=(-0.015, 0.0, -0.012), pr=(4, 2, 0), ch=(2, 2, 0), hr=(-0.07, 0.01, 0.10),
             hl=(-0.02, -0.04, 0.16), fist=0.1)
    js = dict(ST)
    js.update(pel=(0.085, -0.01, 0.99), pr=(2, 10, 0), ch=(-4, 14, -2), hd=(6, -14, 0),
              hr=(1.05, -0.08, 1.40), er=(0.0, -0.6, -0.8), twr=-65.0,
              hl=(0.30, 0.04, 1.46), el=(-0.4, 0.7, -0.9),
              fr=(0.34, -0.18, ANK), kr=(1, -0.2, 0.3),
              fl=(-0.24, 0.19, 0.085), ftl=(-16, 14, 0), tol=14.0, kl=(1, 0.3, 0.1), fist=1.0)
    jr = add(mix(js, ST, 0.55), hr=(-0.04, 0.0, 0.06))
    M["jab"] = [(1, ST), (5, ja, "io"), (7, mix(ja, js, 0.5), "lin"), (9, js, "out3"), (11, add(js, hr=(0.015, 0, -0.005)), "lin"), (15, jr, "io"), (20, ST, "io")]
    # ---------------------------------------------------------------- cross: direto de longe, carrega e explode
    cl = dict(ST)
    cl.update(pel=(-0.05, 0.0, 0.995), pr=(0, 6, 0), ch=(-4, 12, 0), hd=(4, -10, 0),
              hl=(0.20, 0.08, 1.52), el=(-0.7, 0.4, -0.6), twl=0.0,
              hr=(0.40, -0.16, 1.30), er=(-0.4, -0.7, -0.8),
              fl=(-0.27, 0.19, ANK), ftl=(-24, 0, 0), tol=0.0, kl=(1, 0.4, -0.1), fist=1.0)
    cd = dict(ST)
    cd.update(pel=(0.14, 0.0, 0.96), pr=(34, 12, 0), ch=(16, 18, -4), hd=(-24, -14, 0),
              hl=(1.20, 0.00, 1.40), el=(0.0, 0.5, -1.0), twl=-65.0,
              hr=(0.26, -0.10, 1.47), er=(-0.4, -0.7, -0.9),
              fr=(0.30, -0.17, ANK), kr=(1, -0.3, 0.35),
              fl=(-0.21, 0.16, 0.115), ftl=(-4, 42, 0), tol=42.0, kl=(1, -0.1, 0.25), fist=1.0)
    M["cross"] = [(1, ST), (7, cl, "io"), (10, add(cl, pel=(-0.008, 0, -0.004), hl=(-0.01, 0, 0.01)), "io"), (11, mix(add(cl, pel=(-0.008, 0, -0.004), hl=(-0.01, 0, 0.01)), cd, 0.5), "lin"), (13, cd, "out3"), (15, add(cd, hl=(0.02, 0, -0.01)), "lin"), (20, mix(cd, ST, 0.45), "io"), (24, mix(cd, ST, 0.85), "io"), (28, ST, "io")]
    # ---------------------------------------------------------------- kick_front: perna de trás, câmara, empurra
    kw = dict(ST)
    kw.update(pel=(0.06, -0.035, 1.02), pr=(18, 8, 0), ch=(6, 14, 0),
              fl=(-0.22, 0.18, 0.12), ftl=(-18, 42, 0), tol=42.0,
              hl=(0.26, 0.16, 1.20), hr=(0.36, -0.16, 1.18))
    kc = dict(kw)
    kc.update(pel=(0.05, -0.035, 1.035), pr=(12, 0, 0), ch=(4, 10, 0), hd=(0, -6, 0),
              fl=(0.14, 0.12, 0.56), kl=(1, 0.1, 0.6), ftl=(-10, -10, 0), tol=0.0,
              fr=(0.25, -0.17, ANK), ftr=(16, 0, 0), kr=(1, -0.2, 0.05),
              hl=(0.22, 0.24, 1.32), el=(-0.4, 0.8, -0.6), hr=(0.36, -0.22, 1.30), fist=1.0)
    kx = dict(kc)
    kx.update(pel=(0.12, -0.02, 1.02), pr=(8, -14, 0), ch=(2, 4, 0), hd=(0, 8, 0),
              fl=(1.10, 0.06, 0.98), kl=(0.0, 0.3, 1.0), ftl=(-10, -66, 0),
              fr=(0.25, -0.17, ANK), ftr=(22, 0, 0), kr=(1, -0.2, 0.05),
              hl=(-0.02, 0.42, 1.24), el=(-0.6, 0.6, -0.3), hr=(0.34, -0.30, 1.26))
    M["kick_front"] = [(1, ST), (4, kw, "io"), (8, kc, "out"), (9, mix(kc, kx, 0.5), "lin"), (11, kx, "out3"), (14, add(kx, fl=(0.02, 0, 0.01)), "lin"), (18, add(kc, fl=(0.04, 0, 0.02)), "io"), (21, mix(kc, ST, 0.6), "io"), (25, ST, "io")]
    # ---------------------------------------------------------------- kick_round: chute alto, apoio gira, tronco tomba
    rc = dict(ST)
    rc.update(pel=(-0.03, 0.0, 0.975), pr=(22, 10, 0), ch=(10, 16, 0), hd=(-8, -12, 0),
              fr=(0.25, -0.17, ANK), kr=(1, -0.3, 0.3),
              fl=(-0.26, 0.19, 0.10), ftl=(-26, 32, 0), tol=32.0, kl=(1, 0.4, -0.1),
              hl=(0.22, 0.16, 1.24), hr=(0.36, -0.18, 1.26), fist=1.0)
    rk = dict(rc)
    rk.update(pel=(0.02, -0.04, 1.03), pr=(40, -6, -8), ch=(8, 4, 0), hd=(-22, -2, 0),
              fl=(0.04, 0.44, 0.82), kl=(0.3, 0.9, 0.5), ftl=(-10, 30, 0), tol=0.0,
              ftr=(48, 0, 0), kr=(0.6, -0.8, 0.1),
              hl=(-0.08, 0.42, 1.22), el=(-0.6, 0.6, -0.2), hr=(0.36, -0.24, 1.34))
    rx = dict(rk)
    rx.update(pel=(0.08, -0.04, 1.035), pr=(58, -20, -14), ch=(8, -8, 0), hd=(-32, 14, 0),
              fl=(1.04, 0.00, 1.46), kl=(0.0, 0.6, 0.8), ftl=(10, 15, 0),
              ftr=(86, 0, 0), kr=(0.2, -1.0, 0.1),
              hl=(-0.30, 0.42, 1.06), el=(-0.6, 0.6, 0.0), hr=(0.30, -0.32, 1.36))
    rt = dict(rx)
    rt.update(fl=(0.70, -0.30, 1.16), pr=(62, -16, -10), ch=(10, -4, 0), ftr=(94, 0, 0), hl=(-0.22, 0.40, 1.12))
    rr = dict(rk)
    rr.update(pel=(0.02, -0.02, 1.02), pr=(34, 0, -2), ch=(8, 8, 0), hd=(-16, -6, 0),
              fl=(0.12, 0.14, 0.70), kl=(1, 0.2, 0.6), ftl=(-10, 10, 0), ftr=(60, 0, 0), kr=(0.8, -0.6, 0.1),
              hl=(0.10, 0.34, 1.22))
    M["kick_round"] = [(1, ST), (5, rc, "io"), (10, rk, "out"), (11, mix(rk, rx, 0.5), "lin"), (13, rx, "out3"), (16, add(rx, fl=(0.02, -0.05, -0.02)), "lin"), (20, rt, "io"), (25, rr, "io"), (30, mix(rr, ST, 0.6), "io"), (35, ST, "io")]
    # ---------------------------------------------------------------- hit_high / hit_low / block
    hh = dict(ST)
    hh.update(pel=(-0.07, 0.0, 1.02), pr=(8, -8, 0), ch=(0, -18, 0), hd=(0, 10, -4),
              hl=(0.14, 0.24, 1.26), hr=(0.20, -0.22, 1.22), fist=0.6,
              fr=(0.22, -0.17, ANK), fl=(-0.28, 0.19, ANK))
    M["hit_high"] = [(1, ST), (3, hh, "out3"), (7, add(hh, ch=(0, 4, 0), pel=(0.01, 0, -0.005)), "io"), (13, ST, "io")]
    hl_ = dict(ST)
    hl_.update(pel=(-0.06, 0.0, 0.96), pr=(10, 18, 0), ch=(8, 28, 0), hd=(0, -6, 0),
               hl=(0.30, 0.10, 0.94), hr=(0.30, -0.14, 0.90), fist=0.6)
    M["hit_low"] = [(1, ST), (3, hl_, "out3"), (7, add(hl_, ch=(0, -4, 0)), "io"), (13, ST, "io")]
    bl = dict(ST)
    bl.update(pel=(-0.03, 0.0, 0.99), pr=(10, 6, 0), ch=(8, 8, 0), hd=(0, -4, 0),
              hl=(0.34, -0.02, 1.52), el=(-0.1, 0.8, -0.6), twl=-20.0,
              hr=(0.29, -0.11, 1.40), er=(-0.1, -0.8, -0.6), fist=1.0)
    M["block"] = [(1, mix(ST, bl, 0.55), "out"), (3, bl, "out"), (6, add(bl, pel=(-0.006, 0, 0)), "io")]
    # ---------------------------------------------------------------- agachado
    br = add(CR, pel=(0, 0, -0.016), ch=(0, 3, 0), hl=(0, 0, -0.014), hr=(0, 0, -0.014))
    M["crouch"] = [(1, CR), (16, br, "io"), (31, CR, "io")]
    M["crouch_down"] = [(1, mix(ST, CR, 0.38)), (3, mix(ST, CR, 0.82), "out"), (5, add(CR, pel=(0, 0, -0.02)), "out")]
    cb = dict(CR)
    cb.update(pel=(-0.05, 0.0, 0.54), pr=(10, 18, 3), ch=(8, 30, 0), hd=(0, -26, 0),
              hl=(0.36, 0.04, 1.07), el=(-0.1, 0.8, -0.6), hr=(0.32, -0.12, 0.98), er=(-0.1, -0.8, -0.6), fist=1.0)
    M["crouch_block"] = [(1, mix(CR, cb, 0.55), "out"), (3, add(cb, pel=(-0.01, 0, -0.008)), "out"), (5, cb, "io")]
    cpa = add(CR, ch=(-8, 0, 0), hl=(-0.08, 0, 0.02))
    cph = dict(CR)
    cph.update(pel=(0.07, 0.0, 0.55), pr=(30, 22, 2), ch=(26, 16, -4), hd=(-14, -18, 0),
               hl=(0.95, 0.04, 0.72), el=(0.0, 0.6, -1.0), twl=-40.0,
               hr=(0.22, -0.18, 0.92), er=(-0.4, -0.5, -1.0), fist=1.0)
    M["crouch_punch"] = [(1, CR), (3, cpa, "out"), (5, mix(cpa, cph, 0.5), "lin"), (7, cph, "out3"), (9, add(cph, hl=(0.015, 0, 0)), "lin"), (12, mix(cph, CR, 0.4), "io"), (16, CR, "io")]
    CRh = dict(CR, fistr=0.9, clawr=0.0)
    s0 = dict(CR)
    s0.update(pel=(-0.02, 0.02, 0.50), pr=(18, 30, 6), ch=(10, 30, 2), hd=(-4, -26, 0),
              fl=(-0.12, 0.40, 0.12), kl=(0.6, 0.8, 0.2), ftl=(-30, 20, 0), tol=10.0,
              hr=(0.56, -0.30, 0.12), er=(-0.6, -0.7, 0.2), fistr=0.0, clawr=1.0,
              hl=(0.10, 0.34, 0.78), el=(-0.6, 0.7, -0.4))
    s1 = dict(s0)
    s1.update(pel=(0.04, 0.03, 0.47), fl=(0.40, 0.42, 0.10), kl=(0.2, 1.0, 0.4), ftl=(-50, 0, 10))
    s2 = dict(s0)
    s2.update(pel=(0.12, 0.05, 0.43), pr=(30, 34, 8), ch=(16, 30, 4), hd=(-8, -26, 0),
              fl=(1.08, 0.20, 0.095), kl=(0.0, 0.3, 1.0), ftl=(-10, -10, 10), tol=0.0,
              fr=(0.31, -0.26, ANK), kr=(1, -0.4, 0.3),
              hr=(0.60, -0.30, 0.11), hl=(0.02, 0.36, 0.74))
    s3 = add(s2, fl=(0.0, -0.10, 0.0), ftl=(8, 0, 0))
    M["crouch_kick"] = [(1, CR), (3, s0, "out"), (5, s1, "in"), (7, mix(s1, s2, 0.5), "lin"), (9, s2, "out"), (11, s3, "lin"), (13, add(s3, fl=(-0.04, -0.03, 0)), "lin"), (16, mix(s3, s0, 0.6), "io"), (19, mix(s0, CRh, 0.6), "io"), (21, CRh, "io")]
    # ---------------------------------------------------------------- pulos (raiz parada; o jogo faz a parábola)
    up = dict(ST)
    up.update(pel=(0.0, 0.0, 1.02), pr=(-6, 4, 2), ch=(10, 4, 0), hd=(0, -2, 0),
              fr=(0.08, -0.18, 0.09), ftr=(-4, 45, 0), kr=(1, 0, 0), tor=0.0,
              fl=(-0.08, 0.18, 0.12), ftl=(-10, 50, 0), kl=(1, 0.1, 0), tol=0.0,
              hl=(0.30, 0.26, 1.70), el=(-0.2, 0.7, -0.5), hr=(0.26, -0.28, 1.64), er=(-0.2, -0.7, -0.5))
    tuck = dict(up)
    tuck.update(pr=(-4, 22, 2), ch=(12, 20, 0), hd=(0, -18, 0),
                fr=(0.20, -0.20, 0.52), ftr=(-6, 30, 0), kr=(1, 0, 0.6),
                fl=(0.00, 0.20, 0.56), ftl=(-10, 35, 0), kl=(1, 0.1, 0.6),
                hl=(0.46, 0.14, 1.28), el=(-0.1, 0.6, -1.0), hr=(0.40, -0.18, 1.18), er=(-0.1, -0.6, -1.0))
    land = dict(tuck)
    land.update(pr=(-8, 10, 2), ch=(10, 12, 0), hd=(0, -8, 0),
                fr=(0.18, -0.24, 0.16), ftr=(-8, 22, 0), kr=(1, -0.1, 0.1),
                fl=(-0.14, 0.24, 0.20), ftl=(-12, 28, 0), kl=(1, 0.2, 0),
                hl=(0.44, 0.34, 1.36), el=(-0.3, 0.7, -0.6), hr=(0.30, -0.40, 1.26), er=(-0.3, -0.7, -0.6))
    M["jump"] = [(1, up), (5, mix(up, tuck, 0.55), "out"), (9, tuck, "out"),
                 (17, add(tuck, fr=(0, 0, 0.02), fl=(0, 0, 0.02)), "io"), (23, mix(tuck, land, 0.6), "io"),
                 (27, land, "out"), (29, land, "lin")]
    jc = dict(tuck)
    jc.update(fl=(0.32, 0.20, 0.70), kl=(1, 0.1, 0.8), pr=(6, 6, 2))
    kk = dict(tuck)
    kk.update(pr=(24, -10, 4), ch=(10, 6, 0), hd=(-4, 0, 0),
              fl=(0.88, 0.12, 0.55), kl=(0, 0.2, 1), ftl=(-10, 40, 0),
              fr=(0.10, -0.20, 0.56), kr=(1, -0.1, 0.6),
              hl=(-0.04, 0.36, 1.36), el=(-0.6, 0.5, -0.3), hr=(0.32, -0.26, 1.30))
    M["jump_kick"] = [(1, tuck), (3, jc, "out"), (5, mix(jc, kk, 0.7), "out3"), (7, kk, "out"),
                      (11, add(kk, fl=(0.01, 0, -0.01)), "lin"), (15, add(kk, fl=(0.0, 0, -0.02)), "lin")]
    jp = dict(tuck)
    jp.update(pr=(26, 24, 2), ch=(28, 20, -4), hd=(-12, -14, 0),
              hl=(0.80, 0.05, 0.86), el=(0, 0.6, -0.6), twl=-40.0, fist=1.0,
              hr=(0.16, -0.22, 1.24), er=(-0.4, -0.5, -0.8))
    jant = add(tuck, ch=(-8, 4, 0), hl=(-0.12, 0, 0.12))
    M["jump_punch"] = [(1, tuck), (3, jant, "out"), (5, mix(jant, jp, 0.5), "lin"), (7, jp, "out3"), (9, add(jp, hl=(0.01, 0, -0.01)), "lin"), (13, add(jp, hl=(0.0, 0, -0.01)), "lin")]
    # ---------------------------------------------------------------- special: Dobre do Abismo
    sp0 = dict(ST)
    sp0.update(pel=(-0.03, 0.0, 0.975), pr=(8, -4, 0), ch=(2, -10, 0), hd=(0, 6, 0),
               hl=(-0.04, 0.62, 1.58), el=(-0.6, 0.4, -0.7), hr=(-0.04, -0.62, 1.56), er=(-0.6, -0.4, -0.7),
               fr=(0.27, -0.20, ANK), fl=(-0.28, 0.22, ANK), fist=1.0)
    sp1 = dict(sp0)
    sp1.update(pel=(0.02, 0.0, 0.98), pr=(8, 4, 0), ch=(4, 6, 0), hd=(0, -2, 0),
               hl=(0.44, 0.32, 1.68), el=(-0.5, 0.7, -0.4), hr=(0.44, -0.32, 1.66), er=(-0.5, -0.7, -0.4))
    sph = dict(sp1)
    sph.update(pel=(0.06, 0.0, 0.975), pr=(8, 8, 0), ch=(4, 10, 0), hd=(0, -6, 0),
               hl=(0.52, 0.035, 1.67), el=(-0.4, 0.8, -0.5), hr=(0.52, -0.065, 1.65), er=(-0.4, -0.8, -0.5),
               twl=-30.0, twr=30.0)
    sh1 = add(sph, hl=(0.02, 0.012, 0.01), hr=(0.02, -0.012, -0.01), ch=(0, 1.5, 1), hd=(0, 0, 1.5))
    sh2 = add(sph, hl=(0.035, -0.006, -0.008), hr=(0.035, 0.006, 0.008), ch=(0, 2.5, -1), hd=(0, 0, -1.5))
    hold = add(sph, hl=(0.05, 0.0, -0.01), hr=(0.05, 0.0, -0.01), pel=(0.01, 0, -0.005))
    M["special"] = [(1, ST), (6, sp0, "out"), (10, add(sp0, hl=(-0.03, 0.03, 0.03), hr=(-0.03, -0.03, 0.03)), "io"),
                    (13, sp1, "in"), (15, sph, "in3"), (17, sh1, "out"), (19, sh2, "io"), (21, sh1, "io"),
                    (25, hold, "io"), (31, mix(hold, ST, 0.5), "io"), (37, ST, "io")]
    # ---------------------------------------------------------------- victory: bate no próprio elmo e fica imóvel
    v1 = dict(ST)
    v1.update(pel=(-0.02, 0.0, 1.03), pr=(16, 0, 0), ch=(6, 4, 0), hd=(0, -2, 0),
              hr=(0.12, -0.36, 1.86), er=(-0.6, -0.8, 0.3), fist=1.0,
              hl=(0.20, 0.20, 1.06))
    v2 = dict(v1)
    v2.update(hr=(0.06, -0.20, 1.78), er=(-0.4, -0.9, 0.3), hd=(0, -2, 5), ch=(6, 4, 2))
    tall = dict(ST)
    tall.update(pel=(0.0, 0.0, 1.07), pr=(12, 0, 0), ch=(4, 2, 0), hd=(0, -2, 0),
                fr=(0.16, -0.17, ANK), fl=(-0.16, 0.19, ANK), ftl=(-16, 0, 0),
                hl=(0.14, 0.31, 0.98), el=(-0.6, 0.6, 0.0), hr=(0.12, -0.32, 0.98), er=(-0.6, -0.6, 0.0),
                fist=1.0, coil=0.45)
    M["victory"] = [(1, ST), (7, v1, "out"), (10, add(v1, hr=(0.0, -0.02, 0.02)), "io"), (12, v2, "in3"),
                    (14, add(v2, hr=(0.0, -0.03, 0.02), hd=(0, 0, -4)), "out"), (16, add(v1, hd=(0, 0, 3)), "io"),
                    (19, mix(v1, tall, 0.5), "io"), (26, tall, "io"), (45, add(tall, pel=(0, 0, 0.003)), "io")]
    # ---------------------------------------------------------------- intro: correntes desenrolam até o chão e voltam
    i0 = dict(ST)
    i0.update(pel=(0.0, 0.0, 1.07), pr=(10, 2, 0), ch=(2, 6, 0), hd=(0, -8, 0),
              fr=(0.14, -0.17, ANK), fl=(-0.14, 0.19, ANK), ftl=(-16, 0, 0),
              hl=(0.10, 0.33, 1.00), el=(-0.6, 0.6, 0.0), hr=(0.08, -0.34, 1.00), er=(-0.6, -0.6, 0.0),
              fist=1.0, coil=1.0)
    i1 = dict(i0)
    i1.update(hl=(0.16, 0.42, 1.08), hr=(0.14, -0.43, 1.08), hd=(0, -14, 0), ch=(2, 10, 0), coil=0.0)
    i2 = dict(i1)
    i2.update(hl=(0.20, 0.36, 1.30), hr=(0.18, -0.38, 1.28), coil=1.0, hd=(0, -4, 0), ch=(4, 4, 0))
    M["intro"] = [(1, i0), (4, i0, "lin"), (14, i1, "io"), (20, add(i1, pel=(0, 0, -0.005)), "io"),
                  (30, i2, "io"), (38, ST, "io")]
    return M


LOOP_ACTS = {"idle", "walk_fwd", "walk_back", "crouch"}
SPECIAL_LAUNCH_SRC = 15


# =============================================================== andar (pés analíticos, raiz no lugar)
def walk_extra(direction):
    D = 0.30
    def ex(f, P):
        t = ((f - 1) % 30) / 30.0
        order = (("r", ST["fr"], 0.0), ("l", ST["fl"], 0.5)) if direction > 0 else (("l", ST["fl"], 0.0), ("r", ST["fr"], 0.5))
        lifts = {}
        for s, base, t0 in order:
            u = (t - t0) % 1.0
            if u < 0.4:
                k = u / 0.4; e = k * k * (3 - 2 * k)
                off = -D * 0.3 + D * 0.6 * e; lift = 0.06 * math.sin(math.pi * k)
            else:
                k = (u - 0.4) / 0.6; off = D * 0.3 - D * 0.6 * k; lift = 0.0
            off *= direction
            P["f" + s] = (base[0] + off, base[1], base[2] + lift)
            P["ft" + s] = (ST["ft" + s][0], (-8 if direction > 0 else 8) * math.sin(math.pi * min(1, u / 0.4)) if u < 0.4 else 0.0, 0)
            lifts[s] = lift
        bob = 0.016 * (0.5 + 0.5 * math.cos(4 * math.pi * t))
        sw = math.sin(2 * math.pi * t)
        P["pel"] = (ST["pel"][0] + 0.012 * math.cos(4 * math.pi * t), ST["pel"][1] - 0.02 * sw, ST["pel"][2] - bob)
        P["pr"] = (ST["pr"][0] + 4 * sw, ST["pr"][1], ST["pr"][2] + 3 * sw)
        P["ch"] = (ST["ch"][0] - 3 * sw, ST["ch"][1] + 1.5 * math.cos(4 * math.pi * t), ST["ch"][2] - 3.5 * sw)
        P["hl"] = (ST["hl"][0] + 0.04 * sw, ST["hl"][1], ST["hl"][2] + 0.015 * math.cos(4 * math.pi * t))
        P["hr"] = (ST["hr"][0] - 0.035 * sw, ST["hr"][1], ST["hr"][2] + 0.015 * math.cos(4 * math.pi * t))
        return P
    return ex


# =============================================================== correntes
def minarc(a, b):
    return a.rotation_difference(b)


def slerp_dir(a, b, t):
    q = a.rotation_difference(b)
    return Quaternion().slerp(q, t) @ a


def chain_sim(Aseq, coil, loop, sub=6):
    """Aseq: lista de Vector (ponto de pendura) por quadro; devolve direções (5 por quadro) já com o feixe dobrado."""
    n = len(Aseq); L = CH_LEN; g = Vector((0, 0, -9.8)); dt = 1.0 / 30 / sub
    pts = [Aseq[0] + Vector((0, 0, -L * k)) for k in range(CH_N + 1)]
    prev = [p.copy() for p in pts]
    order = ([0] * 30) + (list(range(n)) * (3 if loop else 1))
    res = [None] * n
    last_pass_start = len(order) - n
    for idx, fi in enumerate(order):
        pa = Aseq[fi - 1] if (fi > 0 or loop) and idx > 0 else Aseq[fi]
        pb = Aseq[fi]; c = coil[fi]
        lens = [L, L, max(0.004, L * (1 - c)), max(0.004, L * (1 - c)), L]
        for ss in range(sub):
            A = pa.lerp(pb, (ss + 1) / sub)
            for k in range(1, CH_N + 1):
                v = (pts[k] - prev[k]) * 0.982
                prev[k] = pts[k].copy(); pts[k] = pts[k] + v + g * dt * dt
            pts[0] = A.copy()
            for it in range(10):
                for k in range(1, CH_N + 1):
                    d = pts[k] - pts[k - 1]; ln = max(d.length, 1e-6); diff = (ln - lens[k - 1]) / ln
                    if k == 1: pts[k] -= d * diff
                    else: pts[k] -= d * diff * 0.5; pts[k - 1] += d * diff * 0.5
                pts[0] = A.copy()
                for k in range(1, CH_N + 1):
                    if pts[k].z < 0.025: pts[k].z = 0.025
        if idx >= last_pass_start:
            ds = []
            for k in range(1, CH_N + 1):
                d = pts[k] - pts[k - 1]
                ds.append(d.normalized() if d.length > 1e-5 else Vector((0, 0, -1)))
            # feixe: segmentos 3 e 4 dobram para cima e para baixo (ponta fica a 3 elos de comprimento)
            d2 = ds[1]
            side = d2.cross(Vector((0.3, 1, 0))).normalized() if d2.cross(Vector((0.3, 1, 0))).length > 1e-4 else Vector((1, 0, 0))
            up_ = (-d2 + side * 0.25).normalized(); dn_ = (d2 + side * 0.25).normalized()
            if c > 0:
                ds[2] = slerp_dir(ds[2], up_, c); ds[3] = slerp_dir(ds[3], dn_, c)
            res[fi] = ds
    return res


# =============================================================== escrita das actions
REST_DN = Vector((0, 0, -1))


def write_action(rig, name, frames, loop):
    """frames: lista de (basis dict, loc, H, D, coil). Simula as correntes e grava a action."""
    arm = rig.arm
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    arm.animation_data_create(); arm.animation_data.action = act
    for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
    chains = {}
    for s in "lr":
        A = [fr[2]["chain_%s_1" % s].copy() for fr in frames]
        chains[s] = chain_sim(A, [fr[4] for fr in frames], loop)
    prev = {}
    R0 = rig.R0
    for i, (basis, loc, H, D, coil) in enumerate(frames):
        basis = dict(basis)
        for s in "lr":
            Dp = D["lowerarm_" + s]
            for k in range(1, CH_N + 1):
                b = "chain_%s_%d" % (s, k)
                Dk = minarc(REST_DN, chains[s][i][k - 1])
                basis[b] = R0[b].inverted() @ Dp.inverted() @ Dk @ R0[b]
                Dp = Dk
        f = i + 1
        for b in rig.order:
            q = basis.get(b, Quaternion())
            if b in prev and q.dot(prev[b]) < 0: q = -q
            prev[b] = q
            pb = arm.pose.bones[b]; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group=b)
        pb = arm.pose.bones["pelvis"]; pb.location = loc
        pb.keyframe_insert("location", frame=f, group="pelvis")
    act.use_fake_user = True
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    return act


def keys_frames(rig, keys, extra=None, trim=0):
    full = expand(keys)
    n = int(full[-1][0]) - trim
    out = []
    for f in range(1, n + 1):
        P = sample(full, f)
        if extra: P = extra(f, dict(P))
        basis, loc, H = rig.solve(P)
        out.append((basis, loc, {k: v.copy() for k, v in H.items()}, {k: v.copy() for k, v in rig.D.items()},
                    P.get("coil", 1.0)))
    return out


# =============================================================== knockdown / getup do Morrowen (rotações de mundo)
def retarget_morrowen(rig, names):
    src = "/home/ruina/work/out/morrowen/m_final.blend"
    with bpy.data.libraries.load(src, link=False) as (a, b):
        b.objects = ["Morrowen"]; b.actions = list(names)
    mo = b.objects[0]
    bpy.context.scene.collection.objects.link(mo)
    mo.animation_data_create()
    R0m = {bb.name: bb.matrix_local.to_quaternion() for bb in mo.data.bones}
    H0m = {bb.name: bb.head_local.copy() for bb in mo.data.bones}
    sk = (rig.H0["thigh_l"].z) / (H0m["thigh_l"].z)
    res = {}
    for act in b.actions:
        nm = act.name.split(".")[0]
        mo.animation_data.action = act; mo.animation_data.action_slot = act.slots[0]
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        frames = []
        for f in range(f0, f1 + 1):
            bpy.context.scene.frame_set(f)
            PB = mo.pose.bones
            Dm = {bb.name: PB[bb.name].matrix.to_quaternion() @ R0m[bb.name].inverted() for bb in mo.data.bones}
            pel = PB["pelvis"].head.copy()
            D = {}; H = {}
            for bn in rig.order:
                p = rig.par[bn]
                if p is None: D[bn] = Quaternion(); H[bn] = rig.H0[bn].copy(); continue
                if bn == "pelvis":
                    D[bn] = Dm["pelvis"]; H[bn] = Vector((pel.x * sk, pel.y * sk, pel.z * sk)); continue
                H[bn] = H[p] + D[p] @ (rig.H0[bn] - rig.H0[p])
                if bn in Dm and not bn.startswith(("index", "middle", "ring", "pinky", "thumb")): D[bn] = Dm[bn]
                else: D[bn] = D[p]
            basis = {}
            for bn in rig.order:
                p = rig.par[bn]
                if p is None: basis[bn] = Quaternion(); continue
                basis[bn] = rig.R0[bn].inverted() @ D[p].inverted() @ D[bn] @ rig.R0[bn]
            for k in FIST: basis[k] = FIST[k]
            loc = rig.R0["pelvis"].inverted() @ (H["pelvis"] - rig.H0["pelvis"])
            frames.append((basis, loc, H, D, 1.0))
        res[nm] = frames
    bpy.data.objects.remove(mo, do_unlink=True)
    for act in b.actions: bpy.data.actions.remove(act)
    return res


# =============================================================== main
def atomic_save(path):
    tmp = path + ".tmp.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, path)
    if os.path.exists(tmp + "1"): os.remove(tmp + "1")


def main():
    src = OUT + ("g_final.blend" if ONLY and os.path.exists(OUT + "g_final.blend") else "g_geo.blend")
    bpy.ops.wm.open_mainfile(filepath=src)
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    rig = Rig(arm)
    M = moves()
    M["walk_fwd"] = [(1, ST), (30, ST)]
    M["walk_back"] = [(1, ST), (30, ST)]
    EXTRA = {"walk_fwd": walk_extra(1), "walk_back": walk_extra(-1)}
    allacts = list(M) + ["knockdown", "getup"]
    todo = [a for a in allacts if not ONLY or a in ONLY]
    for name in todo:
        if name in M:
            trim = 1 if name in ("idle", "crouch") else 0
            fr = keys_frames(rig, M[name], EXTRA.get(name), trim)
            act = write_action(rig, name, fr, name in LOOP_ACTS)
            if name == "special": act["evento"] = {"lancar": (SPECIAL_LAUNCH_SRC - 1) // 2}
            print("ACT", name, act.frame_range[:], flush=True)
    rt = [a for a in ("knockdown", "getup") if a in todo]
    if rt:
        R = retarget_morrowen(rig, rt)
        for nm, fr in R.items():
            act = write_action(rig, nm, fr, False)
            if nm == "getup": act["origem_de"] = "knockdown"
            print("ACT", nm, act.frame_range[:], flush=True)
    arm.animation_data.action = None
    atomic_save(OUT + "g_final.blend")
    print("SALVO", sorted(a.name for a in bpy.data.actions))


main()
