"""GRAEL — animações v3 (terceira passada, 18/12): as 23 ações refeitas do zero a partir de poses-chave novas.

uso: ~/bvenv/bin/python grael_v3.py -- [--only a,b] [--out /root/anim3/grael/anim_v3.blend] [--src blend]

Parte do rig/malha do blend original (só leitura) e grava num arquivo novo. Usa o sistema de poses do
morrowen_anim_sf (IK de 2 ossos, só leitura). Espaço do personagem: f = frente na tela, l = lado LONGE da câmera,
u = cima. yaw+ = peito para a câmera (o perfil exato fica em yaw -20, porque a câmera tem yaw 20).

Regras desta passada (brief animacao_v3 + folhas de referência de luta 2D):
 - guarda única (ST) que abre e fecha todas as ações que partem dela; nada de camada aditiva sobre as poses antigas;
 - tudo no plano da tela: giro do peito entre -10 e +38 graus, cabeça (sino) entre -10 e +26 (visor nunca no centro);
 - membro que golpeia totalmente esticado no quadro ativo, na altura do ombro (socos) / quadril / cabeça (chutes);
 - bacia em rampas (nenhum salto num quadro), pé de apoio parado;
 - escala 1,0 em todos os ossos (sem smear);
 - correntes: simulação com gravidade, amortecida, cada elo no máximo 55-70 graus da vertical (nunca vara espetada).
"""
import sys, os, math, json
import bpy
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, "/root/fb")
NO_MAIN = True
import morrowen_anim_sf as MA
from morrowen_anim_sf import W, C, rot, Rig, expand, sample, mix, add, FIST, CLAW

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None):
    return ARGS[ARGS.index(k) + 1] if k in ARGS else d
ONLY = [x for x in (arg("--only", "") or "").split(",") if x]
OUT_BLEND = arg("--out", "/root/anim3/grael/anim_v3.blend")
SRC_BLEND = arg("--src", "/root/blends6/out/grael/g_final.blend")
ANK = 0.075
CH_N = 5
CH_LEN = 0.17

# =============================================================== guarda (ST) e agachado (CR)
# Gigante de sino: base larga (0,56 m), joelhos dobrados, punhos ALTOS e à frente do sino (mão da frente mais
# adiantada e baixa, a de trás junto da borda do sino), os dois punhos separados na silhueta.
ST = dict(pel=(0.0, 0.0, 0.965), pr=(14, 6, 0), ch=(6, 12, 0), hd=(0, -6, 0),
          fr=(0.28, -0.17, ANK), ftr=(8, 0, 0), kr=(1, -0.12, 0.1), tor=0.0,
          fl=(-0.28, 0.19, ANK), ftl=(-24, 0, 0), kl=(1, 0.25, 0.1), tol=0.0,
          hr=(0.46, -0.15, 1.27), er=(-0.35, -0.35, -1.0),
          hl=(0.36, 0.05, 1.33), el=(-0.35, 0.45, -1.0),
          cvl=(0, 0, 0), cvr=(0, 0, 0), wl=(0, 0, 0), wr=(0, 0, 0), twl=0.0, twr=0.0,
          fist=1.0, claw=0.0, coil=1.0)

CR = dict(ST)
CR.update(pel=(0.02, 0.0, 0.575), pr=(14, 20, 0), ch=(6, 14, 0), hd=(0, -20, 0),
          fr=(0.33, -0.21, ANK), ftr=(8, 0, 0), kr=(1, -0.12, 0.5),
          fl=(-0.30, 0.24, ANK), ftl=(-24, 8, 0), kl=(1, 0.18, -0.15), tol=24.0,
          hr=(0.50, -0.15, 0.93), er=(-0.35, -0.35, -1.0),
          hl=(0.40, 0.05, 0.99), el=(-0.35, 0.45, -1.0))


def S(P, **kw):
    """cópia de P com valores substituídos"""
    Q = dict(P); Q.update(kw); return Q


def moves():
    M = {}
    # ---------------------------------------------------------------- idle: balanço nos joelhos (2 cm), punhos firmes
    dn = add(ST, pel=(0.004, 0, -0.022), ch=(0, 1.5, 0), hd=(0, -1, 0), hr=(0.004, 0, -0.016), hl=(0.004, 0, -0.014))
    dn2 = add(ST, pel=(0.006, 0, -0.018), ch=(0, 1.0, 1.0), hr=(0.006, 0, -0.012), hl=(0.002, 0, -0.016))
    M["idle"] = [(1, ST), (10, dn, "io"), (19, ST, "io"), (28, dn2, "io"), (37, ST, "io")]

    # ---------------------------------------------------------------- jab (mão da frente): 3 desenhos + recolhida
    ja = add(ST, pel=(-0.012, 0, -0.008), pr=(3, 0, 0), ch=(2, -2, 0), hr=(-0.05, 0, -0.02))
    js = S(ST, pel=(0.06, 0.0, 0.955), pr=(2, 8, 0), ch=(0, 14, 0), hd=(18, -18, 0),
           hr=(1.30, -0.13, 1.42), er=(-0.2, -0.2, -1.0),
           hl=(0.32, 0.05, 1.32),
           fr=(0.35, -0.17, ANK), kr=(1, -0.12, 0.2), fl=(-0.27, 0.19, ANK + 0.01), tol=10.0)
    jo = add(js, pel=(0.012, 0, -0.004), ch=(0, 2, 0))
    M["jab"] = [(1, ST), (3, ja, "out"), (6, js, "out3"), (8, jo, "lin"), (9, js, "io"),
                (12, mix(js, ST, 0.55), "io"), (16, mix(js, ST, 0.9), "io"), (20, ST, "io")]

    # ---------------------------------------------------------------- cross (mão de trás): carrega, passo, explode
    cw = S(ST, pel=(-0.06, 0.0, 0.95), pr=(4, 4, 0), ch=(0, 10, 0), hd=(14, -8, 0),
           hl=(0.24, 0.10, 1.30), el=(-0.6, 0.35, -0.8),
           hr=(0.50, -0.15, 1.30), fl=(-0.28, 0.19, ANK))
    cx = S(ST, pel=(0.17, 0.0, 0.935), pr=(22, 12, 0), ch=(12, 14, 0), hd=(-12, -16, 0),
           hl=(1.55, 0.04, 1.43), el=(-0.2, 0.2, -1.0),
           hr=(0.32, -0.16, 1.30), er=(-0.4, -0.4, -1.0),
           fr=(0.44, -0.17, ANK), kr=(1, -0.12, 0.3), ftr=(6, 0, 0),
           fl=(-0.26, 0.19, ANK + 0.04), ftl=(-2, 0, 0), tol=38.0, kl=(1, 0.05, 0.1))
    co = add(cx, pel=(0.014, 0, -0.004), ch=(0, 2, 0))
    M["cross"] = [(1, ST), (5, mix(ST, cw, 0.6), "io"), (8, cw, "out"), (10, add(cw, pel=(-0.006, 0, -0.004)), "io"),
                  (13, cx, "out3"), (15, co, "lin"), (17, cx, "io"),
                  (20, mix(cx, ST, 0.3), "io"), (23, mix(cx, ST, 0.6), "io"), (26, mix(cx, ST, 0.88), "io"), (28, ST, "io")]

    # ---------------------------------------------------------------- kick_front: perna da FRENTE (perto), chute de empurrão
    # o pé de trás fica plantado; a bacia passa por cima dele em rampa; joelho sobe na frente; perna estica na
    # altura do quadril; tronco inclina para trás.
    kw = S(ST, pel=(-0.10, 0.02, 0.975), pr=(12, 0, 0), ch=(4, 10, 0), hd=(6, -6, 0),
           fr=(0.24, -0.17, ANK + 0.02), tor=20.0, hr=(0.42, -0.15, 1.30), hl=(0.30, 0.05, 1.36))
    kc = S(kw, pel=(-0.15, 0.03, 0.995), pr=(10, -4, 0), ch=(4, 6, 0), hd=(6, 0, 0),
           fr=(0.16, -0.16, 0.60), kr=(1, 0.0, 0.5), ftr=(8, -20, 0), tor=0.0,
           kl=(1, 0.2, 0.15), hr=(0.36, -0.17, 1.34), hl=(0.28, 0.06, 1.38))
    kx = S(kc, pel=(-0.12, 0.03, 0.99), pr=(10, -18, 0), ch=(4, 2, 0), hd=(6, 14, 0),
           fr=(1.05, -0.14, 1.04), kr=(0.2, 0.0, 1.0), ftr=(8, -60, 0),
           hr=(0.30, -0.22, 1.30), er=(-0.5, -0.4, -0.8), hl=(0.26, 0.10, 1.38))
    ko = add(kx, pr=(0, -2, 0), pel=(0.008, 0, 0))
    M["kick_front"] = [(1, ST), (3, mix(ST, kw, 0.7), "io"), (5, mix(kw, kc, 0.45), "io"), (7, kc, "out"), (10, kx, "out3"), (11, ko, "lin"), (12, kx, "io"),
                       (14, mix(kx, kc, 0.5), "io"), (16, add(kc, fr=(0.04, 0, 0.02)), "io"), (19, mix(kc, kw, 0.7), "io"),
                       (22, mix(kw, ST, 0.6), "io"), (25, ST, "io")]

    # ---------------------------------------------------------------- kick_round: chute alto com a perna de TRÁS (longe)
    # peso vai para o pé da frente em rampa; joelho recolhe à frente do corpo; perna inteira na altura da cabeça;
    # tronco tomba para trás; pé de apoio gira no lugar.
    rl = S(ST, pel=(0.12, -0.03, 0.95), pr=(16, 8, 0), ch=(6, 12, 0), hd=(0, -8, 0),
           hr=(0.44, -0.16, 1.26), hl=(0.30, 0.06, 1.32), fl=(-0.28, 0.19, ANK + 0.02), tol=24.0)
    rk = S(rl, pel=(0.17, -0.05, 0.97), pr=(18, 2, 0), ch=(5, 8, 0),
           fl=(0.02, 0.14, 0.36), kl=(1, 0.0, 0.3), ftl=(-14, 30, 0), tol=10.0)
    rc = S(rl, pel=(0.17, -0.05, 0.985), pr=(22, -6, 0), ch=(4, 4, 0), hd=(-6, 4, 0),
           fl=(0.24, 0.08, 0.66), kl=(1, 0.0, 0.5), ftl=(-10, 30, 0), tol=0.0,
           ftr=(22, 0, 0), kr=(1, -0.15, 0.1),
           hr=(0.30, -0.28, 1.24), er=(-0.6, -0.4, -0.7), hl=(0.34, 0.10, 1.36))
    rx = S(rc, pel=(0.16, -0.06, 0.99), pr=(28, -24, 0), ch=(6, 0, 0), hd=(-14, 16, 0),
           fl=(1.25, 0.02, 1.70), kl=(0.2, 0.0, 1.0), ftl=(-10, -40, 0),
           ftr=(38, 0, 0), kr=(1, -0.2, 0.1),
           hr=(0.08, -0.32, 1.18), er=(-0.6, -0.4, -0.5), hl=(0.30, 0.16, 1.38))
    ro = add(rx, pr=(0, -2, 0))
    rd = S(rc, pel=(0.16, -0.05, 0.975), fl=(-0.12, 0.17, 0.30), kl=(1, 0.1, 0.2), ftl=(-18, 20, 0),
           pr=(18, 2, 0), ch=(5, 8, 0), hd=(0, -4, 0), hr=(0.40, -0.18, 1.26), hl=(0.32, 0.07, 1.33))
    rp = S(rl, pel=(0.10, -0.02, 0.955), fl=(-0.28, 0.19, ANK + 0.01), tol=12.0)
    M["kick_round"] = [(1, ST), (5, rl, "io"), (8, rk, "io"), (10, rc, "out"), (13, rx, "out3"), (15, ro, "lin"), (17, rx, "io"),
                       (20, mix(rx, rc, 0.6), "io"), (23, add(rc, fl=(0.04, 0, 0.02)), "io"), (27, rd, "io"),
                       (30, rp, "io"), (33, mix(rp, ST, 0.75), "io"), (35, ST, "io")]

    # ---------------------------------------------------------------- dano / defesa
    hh = S(ST, pel=(-0.08, 0.0, 0.975), pr=(10, -8, 0), ch=(4, -18, 0), hd=(4, -16, 0),
           hr=(0.36, -0.24, 1.30), er=(-0.6, -0.4, -0.6), hl=(0.24, 0.14, 1.40), el=(-0.6, 0.4, -0.6), fist=0.7,
           fr=(0.27, -0.17, ANK), fl=(-0.29, 0.19, ANK))
    M["hit_high"] = [(1, ST), (3, mix(ST, hh, 0.72), "out"), (5, hh, "out"), (7, add(hh, ch=(0, 3, 0), pel=(0.006, 0, 0)), "io"),
                     (10, mix(hh, ST, 0.5), "io"), (13, ST, "io")]
    hb = S(ST, pel=(-0.09, 0.0, 0.92), pr=(12, 24, 0), ch=(6, 30, 0), hd=(2, -26, 0),
           hr=(0.42, -0.18, 1.08), er=(-0.6, -0.4, -0.8), hl=(0.34, 0.06, 1.12), fist=0.8)
    M["hit_low"] = [(1, ST), (3, mix(ST, hb, 0.62), "out"), (5, hb, "out"), (7, add(hb, ch=(0, -3, 0)), "io"),
                    (10, mix(hb, ST, 0.5), "io"), (13, ST, "io")]
    bl = S(ST, pel=(-0.03, 0.0, 0.955), pr=(12, 8, 0), ch=(6, 14, 0), hd=(2, -10, 0),
           hr=(0.44, -0.14, 1.47), er=(-0.1, -0.2, -1.0), twr=-30.0,
           hl=(0.38, 0.06, 1.53), el=(-0.1, 0.2, -1.0), twl=-30.0)
    M["block"] = [(1, mix(ST, bl, 0.55), "out"), (3, bl, "out"), (6, add(bl, pel=(-0.006, 0, 0)), "io")]

    # ---------------------------------------------------------------- agachado
    CRb = add(CR, pel=(0, 0, -0.016), ch=(0, 1.5, 0), hr=(0, 0, -0.012), hl=(0, 0, -0.012))
    M["crouch"] = [(1, CR), (16, CRb, "io"), (31, CR, "io")]
    M["crouch_down"] = [(1, mix(ST, CR, 0.32)), (3, mix(ST, CR, 0.68), "lin"), (5, CR, "out")]
    cb = S(CR, pel=(-0.03, 0.0, 0.56), pr=(12, 18, 0), ch=(6, 18, 0), hd=(2, -22, 0),
           hr=(0.48, -0.14, 1.12), er=(-0.1, -0.2, -1.0), twr=-30.0,
           hl=(0.42, 0.06, 1.18), el=(-0.1, 0.2, -1.0), twl=-30.0)
    M["crouch_block"] = [(1, mix(CR, cb, 0.55), "out"), (3, cb, "out"), (5, add(cb, pel=(-0.004, 0, 0)), "io")]
    cpa = add(CR, pel=(-0.01, 0, 0), ch=(2, 0, 0), hr=(-0.05, 0, -0.01))
    cpx = S(CR, pel=(0.07, 0.0, 0.565), pr=(4, 18, 0), ch=(0, 12, 0), hd=(16, -16, 0),
            hr=(1.25, -0.13, 1.00), er=(-0.2, -0.2, -1.0), hl=(0.38, 0.05, 0.98),
            fr=(0.38, -0.21, ANK))
    M["crouch_punch"] = [(1, CR), (3, cpa, "out"), (6, cpx, "out3"), (8, add(cpx, pel=(0.01, 0, 0)), "lin"),
                         (10, cpx, "io"), (12, mix(cpx, CR, 0.5), "io"), (14, mix(cpx, CR, 0.85), "io"), (16, CR, "io")]
    # rasteira: perna da FRENTE varre rente ao chão, longa e horizontal; corpo baixo, mão de trás apoiada no chão
    sw0 = S(CR, pel=(-0.04, 0.02, 0.50), pr=(12, 26, 0), ch=(6, 14, 0), hd=(0, -24, 0),
            hl=(0.40, 0.12, 0.72), el=(-0.6, 0.4, -0.6),
            hr=(0.42, -0.18, 0.86), fr=(0.30, -0.21, ANK + 0.02), tor=20.0)
    swx = S(sw0, pel=(-0.10, 0.03, 0.38), pr=(14, 30, 0), ch=(6, 10, 0), hd=(0, -20, 0),
            fr=(1.25, -0.20, 0.02), kr=(0.2, 0.0, 1.0), ftr=(8, -55, 0), tor=0.0,
            fl=(-0.34, 0.24, ANK + 0.03), kl=(1, 0.15, 0.3), ftl=(-24, 30, 0), tol=34.0,
            hl=(0.34, 0.14, 0.58), hr=(0.30, -0.22, 0.80), er=(-0.6, -0.4, -0.6))
    swo = add(swx, pel=(0.01, 0, 0))
    CRh = S(CR, fistl=1.0, clawl=0.0)
    M["crouch_kick"] = [(1, CRh), (4, sw0, "io"), (8, swx, "out3"), (10, swo, "lin"), (12, swx, "io"),
                        (14, mix(swx, sw0, 0.45), "io"), (16, add(sw0, fr=(0.12, 0, 0.0)), "io"), (19, mix(sw0, CRh, 0.7), "io"), (21, CRh, "io")]

    # ---------------------------------------------------------------- pulo (raiz parada; o jogo faz a parábola)
    jprep = S(ST, pel=(0.0, 0.0, 0.905), pr=(14, 16, 0), ch=(6, 12, 0), hd=(0, -12, 0),
              hr=(0.42, -0.16, 1.18), hl=(0.32, 0.06, 1.24))
    jup = S(ST, pel=(0.0, 0.0, 1.05), pr=(12, 0, 0), ch=(4, 4, 0), hd=(0, 0, 0),
            fr=(0.10, -0.16, 0.07), ftr=(8, 40, 0), kr=(1, 0, 0.0),
            fl=(-0.12, 0.18, 0.09), ftl=(-10, 45, 0), kl=(1, 0.1, 0.0),
            hr=(0.44, -0.17, 1.36), er=(-0.3, -0.3, -1.0), hl=(0.34, 0.06, 1.42))
    tuck = S(ST, pel=(0.0, 0.0, 1.02), pr=(12, 14, 0), ch=(6, 16, 0), hd=(0, -16, 0),
             fr=(0.22, -0.18, 0.54), ftr=(8, 20, 0), kr=(1, -0.05, 0.6),
             fl=(0.04, 0.18, 0.58), ftl=(-10, 25, 0), kl=(1, 0.1, 0.6),
             hr=(0.44, -0.16, 1.22), hl=(0.34, 0.06, 1.28))
    land = S(tuck, pr=(12, 6, 0), ch=(6, 10, 0), hd=(0, -8, 0),
             fr=(0.22, -0.18, 0.12), ftr=(8, 10, 0), kr=(1, -0.1, 0.2),
             fl=(-0.18, 0.20, 0.16), ftl=(-16, 18, 0), kl=(1, 0.2, 0.1),
             hr=(0.46, -0.16, 1.28), hl=(0.36, 0.05, 1.34))
    M["jump"] = [(1, jprep), (3, jup, "out"), (5, jup, "lin"), (8, mix(jup, tuck, 0.55), "io"), (11, tuck, "io"), (18, add(tuck, fr=(0, 0, 0.02), fl=(0, 0, 0.02)), "io"),
                 (23, mix(tuck, land, 0.6), "io"), (27, land, "out"), (29, land, "lin")]
    # chute no ar: perna da frente esticada para a frente e um pouco para baixo, a outra recolhida, tronco para trás
    jkc = S(tuck, fr=(0.30, -0.17, 0.66), kr=(1, 0, 0.6), pr=(10, 6, 0))
    jkx = S(tuck, pr=(10, -10, 0), ch=(4, 6, 0), hd=(4, 0, 0),
            fr=(1.05, -0.15, 0.48), kr=(0.3, 0, 1.0), ftr=(8, -40, 0),
            fl=(-0.02, 0.18, 0.60), kl=(1, 0.1, 0.6),
            hr=(0.34, -0.22, 1.30), er=(-0.5, -0.4, -0.8), hl=(0.30, 0.10, 1.36))
    M["jump_kick"] = [(1, tuck), (3, jkc, "out"), (6, jkx, "out3"), (8, add(jkx, pel=(0.01, 0, 0)), "lin"),
                      (11, jkx, "io"), (15, jkx, "lin")]
    # soco no ar: punho da frente esticado na diagonal para baixo, corpo compacto
    jpa = add(tuck, hr=(-0.06, 0, 0.04), ch=(2, -2, 0), fr=(-0.09, 0, 0.02), fl=(-0.09, 0, 0.02))
    jpx = S(tuck, pr=(8, 22, 0), ch=(0, 14, 0), hd=(16, -22, 0),
            hr=(1.35, -0.13, 1.00), er=(-0.2, -0.2, -1.0), hl=(0.32, 0.06, 1.24),
            fr=(0.04, -0.18, 0.58), kr=(1, -0.05, 0.4), fl=(-0.14, 0.18, 0.62), kl=(1, 0.1, 0.4))
    M["jump_punch"] = [(1, tuck), (3, jpa, "out"), (6, jpx, "out3"), (8, add(jpx, pel=(0.01, 0, 0)), "lin"),
                       (10, jpx, "io"), (13, jpx, "lin")]

    # ---------------------------------------------------------------- special: Badalada (ergue o punho e bate no alto do sino)
    M["special"] = badalada_keys(37, ini=1, up=8, top=12, bate=15, solta=24, fim=37)

    # ---------------------------------------------------------------- victory: quadros 2..10 = bater no sino (usado pela Badalada
    # no jogo: sobe 2-4, bate em 4,5, segura até 7,5, desce até 10,5), depois pose de vitória: punho erguido, peito aberto.
    vk = badalada_keys(22, ini=1, up=5, top=8, bate=10, solta=17, fim=22, guarda_fim=False)
    vt = S(ST, pel=(0.0, 0.0, 1.02), pr=(10, 0, 0), ch=(4, -4, 0), hd=(0, 4, 0),
           fr=(0.20, -0.17, ANK), fl=(-0.20, 0.19, ANK), kr=(1, -0.1, 0.0), kl=(1, 0.2, 0.0),
           hr=(0.22, -0.30, 1.98), er=(-0.6, -0.6, 0.2), hl=(0.20, 0.30, 1.00), el=(-0.6, 0.6, -0.2),
           coil=0.35)
    vt2 = add(vt, pel=(0, 0, 0.004), hr=(0.0, 0, 0.01))
    M["victory"] = vk + [(27, mix(vk[-1][1], vt, 0.6), "io"), (31, vt, "out"), (38, vt2, "io"), (45, vt, "io")]

    # ---------------------------------------------------------------- intro: correntes soltas até o chão, bate os punhos e entra em guarda
    i0 = S(ST, pel=(0.0, 0.0, 1.03), pr=(10, 2, 0), ch=(4, 4, 0), hd=(0, -4, 0),
           fr=(0.16, -0.17, ANK), fl=(-0.18, 0.19, ANK), kr=(1, -0.1, 0.0), kl=(1, 0.2, 0.0), ftl=(-16, 0, 0),
           hr=(0.14, -0.32, 1.00), er=(-0.6, -0.6, 0.0), hl=(0.10, 0.32, 1.02), el=(-0.6, 0.6, 0.0), coil=0.0)
    i1 = S(i0, hr=(0.40, -0.14, 1.30), er=(-0.4, -0.5, -0.8), hl=(0.30, 0.12, 1.34), el=(-0.4, 0.5, -0.8),
           pel=(0.0, 0.0, 1.02), ch=(4, 8, 0), coil=0.3)
    i2 = S(i1, hr=(0.40, -0.03, 1.32), hl=(0.38, 0.04, 1.34), pel=(0.0, 0.0, 1.00), ch=(4, 12, 0), hd=(0, -10, 0))
    i3 = add(i2, pel=(0, 0, -0.012), ch=(0, 2, 0))
    M["intro"] = [(1, i0), (4, i0, "lin"), (12, i1, "io"), (15, i2, "in"), (17, i3, "out"), (22, i2, "io"),
                  (30, mix(i2, ST, 0.6), "io"), (38, ST, "io")]
    return M


def badalada_keys(n, ini, up, top, bate, solta, fim, guarda_fim=True):
    """punho de perto sobe acima do sino e desce batendo no alto dele (pancada com peso: joelhos afundam)."""
    a0 = S(ST, pel=(-0.02, 0.0, 0.975), pr=(14, 2, 0), ch=(6, 6, 0), hd=(0, -6, 0),
           hr=(0.46, -0.24, 1.78), er=(0.4, -0.5, -0.8), hl=(0.34, 0.06, 1.30))
    a1 = S(a0, pel=(-0.03, 0.0, 0.99), pr=(14, -4, 0), ch=(6, -2, 0), hd=(0, -2, 0),
           hr=(0.40, -0.24, 2.25), er=(0.6, -0.5, 0.2), hl=(0.32, 0.08, 1.28))
    hit = S(a1, pel=(0.0, 0.0, 0.945), pr=(14, 8, 0), ch=(6, 8, 0), hd=(0, -6, 0),
            hr=(0.17, -0.12, HIT_Z), er=(0.7, -0.35, 0.6), hl=(0.30, 0.08, 1.24))
    hit2 = add(hit, pel=(0, 0, -0.008), hd=(0, 0, 2))
    keys = [(ini, ST), (up, a0, "io"), (top, a1, "out"), (bate, hit, "in3"), (bate + 2, hit2, "out"),
            (solta, add(hit, hd=(0, 0, -1)), "io")]
    if guarda_fim:
        keys.append((fim, ST, "io"))
    else:
        keys.append((fim, mix(hit, ST, 0.75), "io"))
    return keys


HIT_Z = 1.86   # altura do punho no alto do sino (ajustada pela medição do sino)

NO_SETTLE = {"knockdown", "jump", "jump_kick", "jump_punch", "victory", "block", "crouch_block", "crouch_down"}
LOOP_ACTS = {"idle", "walk_fwd", "walk_back", "crouch"}


# =============================================================== andar (ciclo de 2 passos em 30 quadros, guarda mantida)
def walk_extra(direction):
    D = 0.30
    def ex(f, P):
        t = ((f - 1) % 30) / 30.0
        order = (("r", ST["fr"], 0.0), ("l", ST["fl"], 0.5)) if direction > 0 else (("l", ST["fl"], 0.0), ("r", ST["fr"], 0.5))
        for s, base, t0 in order:
            u = (t - t0) % 1.0
            if u < 0.4:
                k = u / 0.4; e = k * k * (3 - 2 * k)
                off = -D * 0.3 + D * 0.6 * e; lift = 0.07 * math.sin(math.pi * k)
            else:
                k = (u - 0.4) / 0.6; off = D * 0.3 - D * 0.6 * k; lift = 0.0
            off *= direction
            P["f" + s] = (base[0] + off, base[1], base[2] + lift)
        bob = 0.022 * (0.5 + 0.5 * math.cos(4 * math.pi * t))
        sw = math.sin(2 * math.pi * t)
        P["pel"] = (ST["pel"][0] + 0.01 * math.cos(4 * math.pi * t), ST["pel"][1] - 0.02 * sw, ST["pel"][2] - bob)
        P["pr"] = (ST["pr"][0] + 3 * sw, ST["pr"][1], ST["pr"][2] + 2 * sw)
        P["ch"] = (ST["ch"][0] - 2 * sw, ST["ch"][1] + 1.5 * math.cos(4 * math.pi * t), ST["ch"][2] - 2 * sw)
        P["hr"] = (ST["hr"][0] + 0.02 * sw, ST["hr"][1], ST["hr"][2] - bob * 0.6)
        P["hl"] = (ST["hl"][0] - 0.02 * sw, ST["hl"][1], ST["hl"][2] - bob * 0.6)
        return P
    return ex


# =============================================================== queda e levantar (poses à mão)
def fall_keys():
    # tomba para trás como uma torre (pivô nos pés, o jogo põe o ponto mais baixo no chão), bate de costas,
    # quica e fica deitado com a cabeça para TRÁS (longe de quem bateu).
    k1 = S(ST, pel=(-0.08, 0.0, 0.97), pr=(10, -8, 0), ch=(4, -14, 0), hd=(4, -14, 0),
           hr=(0.30, -0.30, 1.36), er=(-0.6, -0.5, -0.4), hl=(0.20, 0.20, 1.46), el=(-0.6, 0.5, -0.4), fist=0.6)
    k2 = S(k1, pel=(-0.30, 0.0, 0.88), pr=(10, -40, 0), ch=(4, -12, 0), hd=(2, -10, 0),
           fr=(0.36, -0.17, ANK + 0.10), kr=(1, -0.1, 0.3), fl=(0.10, 0.19, ANK + 0.25), kl=(1, 0.2, 0.6),
           hr=(0.10, -0.40, 1.50), hl=(-0.10, 0.36, 1.56), coil=0.6)
    k3 = S(k2, pel=(-0.50, 0.0, 0.55), pr=(10, -70, 0), ch=(4, -8, 0), hd=(0, -6, 0),
           fr=(0.30, -0.17, 0.60), kr=(1, -0.1, 0.6), fl=(0.20, 0.19, 0.80), kl=(1, 0.2, 0.8),
           hr=(-0.30, -0.45, 1.15), hl=(-0.45, 0.40, 1.20))
    k4 = S(k3, pel=(-0.62, 0.0, 0.10), pr=(10, -90, 0), ch=(4, -2, 0), hd=(0, 4, 0),
           fr=(0.28, -0.17, 0.20), kr=(1, -0.1, 0.9), fl=(0.16, 0.19, 0.24), kl=(1, 0.2, 0.9),
           hr=(-0.55, -0.42, 0.20), er=(0.2, -0.6, 0.6), hl=(-0.62, 0.42, 0.22), el=(0.2, 0.6, 0.6), coil=0.3)
    k5 = add(k4, pel=(0.0, 0, 0.08), pr=(0, 6, 0), fr=(0, 0, 0.10), fl=(0, 0, 0.12), hr=(0, 0, 0.08), hl=(0, 0, 0.10))
    k6 = S(k4, pel=(-0.62, 0.0, 0.08), pr=(10, -92, 0), ch=(4, 0, 0), hd=(0, 6, 0),
           fr=(0.30, -0.17, 0.12), kr=(1, -0.1, 1.0), fl=(0.12, 0.19, 0.24), kl=(1, 0.2, 1.0),
           hr=(-0.40, -0.46, 0.13), er=(0.3, -0.6, 0.5), hl=(-0.48, 0.46, 0.15), el=(0.3, 0.6, 0.5), fist=0.5, coil=0.2)
    k7 = add(k6, pel=(0, 0, -0.005), ch=(0, 1, 0))
    return [(1, ST), (4, k1, "out"), (10, mix(k1, k2, 0.6), "io"), (14, k2, "io"), (19, mix(k2, k3, 0.6), "io"), (23, k3, "io"),
            (27, mix(k3, k4, 0.7), "io"), (30, k4, "out"), (33, k5, "out"), (37, k6, "in"),
            (48, k7, "io"), (69, k6, "io")], k6


def getup_keys(lying):
    # 4 desenhos: rola para o lado e apoia a mão -> ajoelha num joelho -> agachado subindo -> guarda
    g1 = S(lying, pel=(-0.58, 0.0, 0.24), pr=(10, -50, 0), ch=(4, 30, 0), hd=(0, -10, 0),
           fr=(0.10, -0.17, ANK + 0.02), kr=(1, -0.1, 0.8), fl=(-0.05, 0.19, 0.12), kl=(1, 0.2, 0.6),
           hr=(-0.50, -0.40, 0.12), er=(-0.6, -0.4, 0.2), hl=(-0.20, 0.30, 0.95), el=(-0.6, 0.5, -0.4), claw=0.8, fist=0.2)
    g2 = S(CR, pel=(-0.50, 0.0, 0.52), pr=(12, 24, 0), ch=(6, 18, 0), hd=(0, -20, 0),
           fr=(-0.20, -0.21, ANK), kr=(1, -0.12, 0.5), fl=(-0.80, 0.24, 0.10), kl=(1, 0.18, -0.3), ftl=(-24, 30, 0), tol=30.0,
           hr=(-0.02, -0.26, 0.10), er=(-0.6, -0.4, 0.0), hl=(-0.20, 0.10, 0.92), claw=0.6, fist=0.4)
    g3 = S(CR, pel=(-0.50, 0.0, 0.78), pr=(14, 16, 0), ch=(6, 14, 0), hd=(0, -14, 0),
           fr=(-0.22, -0.18, ANK), fl=(-0.74, 0.20, ANK), ftl=(-24, 0, 0), tol=0.0, kl=(1, 0.25, 0.1),
           hr=(-0.04, -0.15, 1.10), hl=(-0.12, 0.05, 1.16))
    end = add(ST, pel=(-0.50, 0, 0), fr=(-0.50, 0, 0), fl=(-0.50, 0, 0), hr=(-0.50, 0, 0), hl=(-0.50, 0, 0))
    return [(1, lying), (4, lying, "lin"), (9, g1, "io"), (14, g1, "lin"), (18, g2, "io"), (22, g2, "lin"),
            (26, g3, "io"), (29, end, "io"), (32, end, "lin")]


# =============================================================== correntes (verlet com gravidade + limites de ângulo)
def fold(ds, c):
    ds = list(ds)
    d2 = ds[1]
    sx = d2.cross(Vector((0.3, 1, 0)))
    side = sx.normalized() if sx.length > 1e-4 else Vector((1, 0, 0))
    up_ = (-d2 + side * 0.25).normalized(); dn_ = (d2 + side * 0.25).normalized()
    if c > 0:
        ds[2] = slerp_dir(ds[2], up_, c); ds[3] = slerp_dir(ds[3], dn_, c)
    return ds


def chain_sim(Aseq, coil, loop, sub=6, settle=True):
    n = len(Aseq); L = CH_LEN; g = Vector((0, 0, -9.8)); dt = 1.0 / 30 / sub
    pts = [Aseq[0] + Vector((0, 0, -L * k)) for k in range(CH_N + 1)]
    prev = [p.copy() for p in pts]
    order = ([0] * 40) + (list(range(n)) * (3 if loop else 1))
    res = [None] * n
    last = len(order) - n
    MAXANG = [40, 50, 60, 70, 75]
    for idx, fi in enumerate(order):
        pa = Aseq[fi - 1] if (fi > 0 or loop) and idx > 0 else Aseq[fi]
        pb = Aseq[fi]; c = coil[fi]
        lens = [L] * CH_N   # física com elos inteiros; o feixe (coil) é só na exibição
        for ss in range(sub):
            A = pa.lerp(pb, (ss + 1) / sub)
            for k in range(1, CH_N + 1):
                v = (pts[k] - prev[k]) * 0.86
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
            # limite de ângulo de cada elo em relação à vertical (corrente pesada nunca vira vara)
            for k in range(1, CH_N + 1):
                d = pts[k] - pts[k - 1]; ln = d.length
                if ln < 1e-6: continue
                dn = d / ln; ang = math.degrees(math.acos(max(-1, min(1, -dn.z))))
                if pts[k].z < 0.04 or pts[k - 1].z < 0.04 + ln * 0.8:
                    continue          # elo deitado no chão: o chão manda, não o limite de ângulo
                if ang > MAXANG[k - 1]:
                    h = Vector((dn.x, dn.y, 0))
                    h = h.normalized() if h.length > 1e-6 else Vector((1, 0, 0))
                    a = math.radians(MAXANG[k - 1])
                    nd = h * math.sin(a) + Vector((0, 0, -math.cos(a)))
                    newp = pts[k - 1] + nd * ln
                    prev[k] = prev[k] + (newp - pts[k]) * 0.5
                    pts[k] = newp
        if idx >= last:
            ds = []
            for k in range(1, CH_N + 1):
                d = pts[k] - pts[k - 1]
                ds.append(d.normalized() if d.length > 1e-5 else Vector((0, 0, -1)))
            res[fi] = fold(ds, c)
    if settle and not loop and n > 6:
        # os 4 últimos quadros assentam a corrente pendurada (igual à guarda): a troca para a idle não pula
        for j in range(4):
            fi = n - 4 + j; w = (j + 1) / 4.0
            rest = fold([Vector((0, 0, -1))] * CH_N, coil[fi])
            res[fi] = [slerp_dir(a, b, w) for a, b in zip(res[fi], rest)]
    return res


def slerp_dir(a, b, t):
    q = a.rotation_difference(b)
    return Quaternion().slerp(q, t) @ a


REST_DN = Vector((0, 0, -1))


def write_action(rig, name, frames, loop):
    arm = rig.arm
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    arm.animation_data_create(); arm.animation_data.action = act
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"; pb.scale = (1, 1, 1)
    chains = {}
    for s in "lr":
        A = [fr[2]["chain_%s_1" % s].copy() for fr in frames]
        chains[s] = chain_sim(A, [fr[4] for fr in frames], loop, settle=name not in NO_SETTLE)
    prev = {}
    R0 = rig.R0
    for i, (basis, loc, H, D, coil) in enumerate(frames):
        basis = dict(basis)
        for s in "lr":
            Dp = D["lowerarm_" + s]
            for k in range(1, CH_N + 1):
                b = "chain_%s_%d" % (s, k)
                Dk = REST_DN.rotation_difference(chains[s][i][k - 1])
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


def yaw_of(q):
    f = q @ Vector((0, -1, 0))
    return math.degrees(math.atan2(-f.x, -f.y))


CHECK = []


def keys_frames(rig, keys, extra=None, trim=0, name=""):
    full = expand(keys)
    n = int(full[-1][0]) - trim
    out = []
    for f in range(1, n + 1):
        P = sample(full, f)
        if extra: P = extra(f, dict(P))
        basis, loc, H = rig.solve(P)
        D = rig.D
        R0 = rig.R0
        yc = yaw_of(D["spine_03"] @ R0["spine_03"] @ R0["spine_03"].inverted())
        yh = yaw_of(D["head"])
        yp = yaw_of(D["pelvis"])
        CHECK.append((name, f, round(yp), round(yaw_of(D["spine_03"])), round(yh)))
        out.append((basis, loc, {k: v.copy() for k, v in H.items()}, {k: v.copy() for k, v in D.items()},
                    P.get("coil", 1.0)))
    return out


def atomic_save(path):
    bpy.ops.file.make_paths_absolute()
    tmp = path + ".tmp.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, path)
    if os.path.exists(tmp + "1"): os.remove(tmp + "1")


def main():
    src = OUT_BLEND if (ONLY and os.path.exists(OUT_BLEND)) else SRC_BLEND
    bpy.ops.wm.open_mainfile(filepath=src)
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    for b in arm.data.bones: b.inherit_scale = "FULL"
    rig = Rig(arm)
    M = moves()
    M["walk_fwd"] = [(1, ST), (30, ST)]
    M["walk_back"] = [(1, ST), (30, ST)]
    EXTRA = {"walk_fwd": walk_extra(1), "walk_back": walk_extra(-1)}
    fk, lying = fall_keys()
    M["knockdown"] = fk
    M["getup"] = getup_keys(lying)
    todo = [a for a in M if not ONLY or a in ONLY]
    for name in todo:
        trim = 1 if name in ("idle", "crouch") else 0
        fr = keys_frames(rig, M[name], EXTRA.get(name), trim, name)
        act = write_action(rig, name, fr, name in LOOP_ACTS)
        if name == "special": act["evento"] = {"lancar": 7}
        if name == "getup": act["origem_de"] = "knockdown"
        print("ACT", name, act.frame_range[:], flush=True)
    arm.animation_data.action = None
    # giros (pelve/peito/cabeça) por ação: mín e máx
    by = {}
    for nm, f, yp, yc, yh in CHECK:
        d = by.setdefault(nm, [999, -999, 999, -999, 999, -999])
        d[0] = min(d[0], yp); d[1] = max(d[1], yp); d[2] = min(d[2], yc); d[3] = max(d[3], yc); d[4] = min(d[4], yh); d[5] = max(d[5], yh)
    for nm, d in by.items():
        print("YAW %-13s pelve %4d..%4d  peito %4d..%4d  cabeca %4d..%4d" % (nm, *d))
    atomic_save(OUT_BLEND)
    print("SALVO", OUT_BLEND, sorted(a.name for a in bpy.data.actions))


main()
