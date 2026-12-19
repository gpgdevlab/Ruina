"""THALLOW v3 (3ª passada, 18/12): as 23 ações refeitas do zero, com a lógica de movimento das folhas de SF2.

uso: ~/bvenv/bin/python thallow_v3.py -- [--only a,b] [--out arquivo.blend]
Parte de /root/blends6/out/thallow/t_anim.blend (rig, malha, materiais, adaga), APAGA as actions antigas da
lista e cria as novas pelo kit de poses (thallow_posekit, IK de 2 ossos), grava /root/anim4/thallow/anim_v4.blend.

Regras desta passada (brief animacao_v3):
- nada de camada aditiva: cada ação tem chaves novas;
- escala 1 em todos os ossos (só o Root escala na poça do especial/intro; mãos e pés HERDAM a escala = FULL);
- giro do peito (pelve + tórax) sempre entre 10 e 46 graus para a câmera: nunca de frente nem de costas;
- membro que golpeia vai ESTICADO no plano da tela (componente l constante), saindo do ombro/quadril;
- bacia entra e sai em rampas de 2-3 quadros do jogo (4-6 da action), voltando à guarda dentro da janela que o
  jogo mostra (fim = ativo + recup*vel);
- capa: mola com gravidade e atraso + viés para trás (não fecha nem fica tábua); fiapos engrossados (>= 1,5 px).
Espaço do personagem: f = frente (+X tela), l = esquerda dele (longe da câmera), u = cima. yaw+ = peito p/ câmera.
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, "/root/fb")
import thallow_posekit as K
from thallow_posekit import add, mix

SRC = "/root/blends6/out/thallow/t_anim.blend"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = []
if "--only" in ARGS: ONLY = ARGS[ARGS.index("--only") + 1].split(",")
OUTF = ARGS[ARGS.index("--out") + 1] if "--out" in ARGS else "/root/anim4/thallow/anim_v4.blend"

bpy.ops.wm.open_mainfile(filepath=SRC)
arm = bpy.data.objects["Thallow"]
sc = bpy.context.scene
for b in arm.data.bones:          # garantia: herança de escala normal em todos os ossos (poça achata tudo junto)
    b.inherit_scale = "FULL"
rig = K.Rig(arm)


# ============================================================== utilidades
def H_of(P):
    _, _, H = rig.solve(P)
    return H


def C(v):
    return Vector((-v.y, v.x, v.z))     # mundo -> personagem (f, l, u)


def straight(P, side, kind, d, frac=0.985):
    """estica o braço/perna 'side' na direção d (f,l,u) a partir do ombro/quadril: devolve o alvo do IK."""
    H = H_of(P)
    root = "upperarm_" if kind == "arm" else "thigh_"
    S = C(H[root + side])
    L1, L2 = rig.len[kind + "_" + side]
    dv = Vector(d).normalized()
    T = S + dv * (L1 + L2) * frac
    return (round(T.x, 4), round(T.y, 4), round(T.z, 4))


def arm_to(P, side, d, frac=0.985, **kw):
    Q = dict(P); Q.update(kw)
    Q["h" + side] = straight(Q, side, "arm", d, frac)
    return Q


def leg_to(P, side, d, frac=0.98, **kw):
    Q = dict(P); Q.update(kw)
    Q["f" + side] = straight(Q, side, "leg", d, frac)
    return Q


# ============================================================== poses-base
G = {   # guarda baixa de ladino (a mesma da idle; todas as ações partem dela e voltam para ela)
    "pel": (0.0, 0.0, 0.76), "pr": (26, 14, 0), "ch": (8, 12, 0), "hd": (-6, -22, 0),
    "fr": (0.30, -0.19, 0.075), "ftr": (-12, 0, 0), "kr": (1.0, -0.35, 0.1), "tor": 0.0,
    "fl": (-0.30, 0.15, 0.10), "ftl": (-30, 28, 0), "kl": (1.0, 0.35, -0.1), "tol": 28.0,
    "hr": (0.42, -0.20, 1.12), "er": (-0.1, -0.6, -0.8),
    "hl": (0.32, 0.05, 1.27), "el": (-0.3, 0.5, -0.8),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
    "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0,
}
CR = dict(G)   # agachado de ninja: base larga, joelho da frente alto, guarda na altura do queixo
CR.update({"pel": (-0.03, 0.0, 0.45), "pr": (24, 24, 0), "ch": (8, 14, 0), "hd": (-6, -30, 0),
           "fr": (0.30, -0.20, 0.075), "ftr": (-10, 0, 0), "kr": (1.0, -0.4, 0.4),
           "fl": (-0.32, 0.16, 0.10), "ftl": (-25, 45, 0), "kl": (1.0, 0.25, -0.5), "tol": 45.0,
           "hr": (0.40, -0.21, 0.84), "er": (-0.1, -0.6, -0.8),
           "hl": (0.30, 0.06, 0.97), "el": (-0.3, 0.5, -0.8)})
TUCK = dict(G)  # no alto do pulo: compacto, joelhos no peito
TUCK.update({"pel": (0.0, 0.0, 0.98), "pr": (22, 30, 0), "ch": (6, 24, 0), "hd": (-4, -36, 0),
             "fr": (0.18, -0.18, 0.60), "ftr": (-10, 30, 0), "kr": (1, -0.1, 0.7), "tor": 0.0,
             "fl": (0.02, 0.16, 0.56), "ftl": (-10, 40, 0), "kl": (1, 0.1, 0.7), "tol": 0.0,
             "hr": (0.40, -0.14, 1.06), "er": (-0.3, -0.6, -0.6), "hl": (0.36, 0.06, 1.16), "el": (-0.3, 0.6, -0.6)})


def moves():
    M = {}
    # ---------------------------------------------------- idle (loop): respira baixo, ombros e joelhos
    b1 = add(G, pel=(0.0, 0.0, -0.020), pr=(0, 2, 0), ch=(0, 3, 0), hd=(0, -2, 0),
             hr=(0.0, 0.0, -0.025), hl=(0.0, 0.0, -0.022), wr=(0, 0, 6))
    b2 = add(G, pel=(0.0, 0.0, -0.006), ch=(0, -1, 0), hr=(0.01, 0, 0.006), hl=(0.008, 0, 0.004), wr=(0, 0, -4))
    M["idle"] = [(1, G), (9, b1, "io"), (17, add(G, pel=(0, 0, -0.010)), "io"), (25, b2, "io"), (31, G, "io")]
    M["walk_fwd"] = [(1, G), (31, G)]
    M["walk_back"] = [(1, G), (31, G)]

    # ---------------------------------------------------- JAB (8 desenhos): mão de perto (lâmina), reto no ombro
    # antecipação curta (1 desenho), braço TOTALMENTE esticado na altura do ombro em q2-q3; o tronco vira
    # para o perfil (ombro de perto entra no golpe), a bacia avança 4 cm e volta em rampa.
    ja = add(G, pel=(0.0, 0, -0.008), pr=(2, 0, 0), ch=(4, 2, 0), hr=(-0.06, 0.0, 0.03), hl=(0.0, 0.0, 0.02))
    js = dict(G)
    js.update({"pel": (0.10, 0.0, 0.74), "pr": (14, 16, 0), "ch": (0, 10, 0), "hd": (8, -18, 0),
               "fr": (0.37, -0.19, 0.075), "hl": (0.24, 0.07, 1.24), "el": (-0.3, 0.5, -0.8),
               "er": (0.0, -0.4, -1.0), "twr": -20.0})
    js = arm_to(js, "r", (1.0, 0.04, 0.02))
    jx = arm_to(js, "r", (1.0, 0.04, 0.0), frac=0.97)
    jr = mix(js, G, 0.5)
    M["jab"] = [(1, G), (3, ja, "out"), (5, js, "out3"), (7, jx, "lin"), (10, jr, "io"), (13, mix(js, G, 0.88), "io"), (16, G, "io")]

    # ---------------------------------------------------- DIRETO (11 desenhos): braço de longe, passo largo
    # antecipação (q1-q2): recua o ombro e a bacia, punho junto ao queixo; ativo q3-q5 com o braço todo
    # esticado na altura do ombro, pé da frente dá um passo de 10 cm, bacia avança 17 cm; a mão da lâmina
    # recolhe na cintura (fica visível, separada). Giro do peito no máximo 44 graus.
    ca = dict(G)
    ca.update({"pel": (-0.02, 0.0, 0.74), "pr": (16, 14, 0), "ch": (4, 14, 0), "hd": (-2, -20, 0),
               "hl": (0.12, 0.10, 1.26), "el": (-0.6, 0.6, -0.4), "hr": (0.26, -0.27, 1.04), "er": (-0.5, -0.6, -0.5)})
    cx = dict(G)
    cx.update({"pel": (0.14, 0.0, 0.70), "pr": (30, 16, 0), "ch": (14, 8, 0), "hd": (-14, -10, 0),
               "fr": (0.42, -0.19, 0.075), "kr": (1, -0.3, 0.2), "ftr": (-8, 0, 0),
               "fl": (-0.30, 0.15, 0.10), "ftl": (-35, 34, 0), "tol": 34.0,
               "el": (0.0, 0.4, -1.0), "twl": -50.0,
               "hr": (0.12, -0.30, 0.96), "er": (-0.6, -0.5, -0.4)})
    cx = arm_to(cx, "l", (1.0, -0.12, 0.0))
    cxo = arm_to(cx, "l", (1.0, -0.12, -0.02), frac=0.975)
    cr1 = mix(cx, G, 0.45)
    M["cross"] = [(1, G), (3, mix(G, ca, 0.6), "out"), (5, ca, "io"), (7, cx, "out3"), (9, cxo, "lin"), (11, cx, "lin"),
                  (14, cr1, "io"), (17, mix(cx, G, 0.8), "io"), (20, mix(cx, G, 0.95), "io"), (22, G, "io")]

    # ---------------------------------------------------- CHUTE FRONTAL (11 desenhos): perna de longe (a de trás)
    # q1: a bacia passa para cima do pé da frente (apoio, fixo) com os dois pés no chão; q2: o joelho de trás
    # recolhe NA FRENTE do corpo; q3-q4: a perna estica inteira na altura do quadril, tronco inclina para trás;
    # q5: recolhe o joelho; q6-q7: o pé volta para trás e a bacia volta em rampa; guarda no q8-q9 (o jogo corta no q9).
    kc = dict(G)
    kc.update({"pel": (0.15, 0.0, 0.86), "pr": (30, 4, 0), "ch": (6, 4, 0), "hd": (-8, -10, 0),
               "fl": (0.30, 0.12, 0.56), "ftl": (-10, 40, 0), "kl": (1, 0.2, 0.6), "tol": 0.0,
               "ftr": (0, 0, 0), "kr": (1, -0.4, 0.1),
               "hr": (0.40, -0.24, 1.16), "hl": (0.22, 0.10, 1.28)})
    kx = dict(kc)
    kx.update({"pel": (0.18, 0.0, 0.88), "pr": (32, -8, 0), "ch": (4, -10, 0), "hd": (-6, 8, 0),
               "ftl": (-6, -40, 0), "kl": (0.2, 0.1, 1), "hr": (0.36, -0.28, 1.16), "er": (-0.4, -0.6, -0.5),
               "hl": (0.12, 0.16, 1.22)})
    kx = leg_to(kx, "l", (1.0, -0.10, 0.06))
    kxo = leg_to(kx, "l", (1.0, -0.10, 0.03), frac=0.97)
    kd = dict(kc); kd.update({"fl": (0.22, 0.13, 0.40), "pel": (0.15, 0.0, 0.85), "kl": (1, 0.3, 0.4)})
    ke = dict(G); ke.update({"pel": (0.15, 0.0, 0.80), "fl": (-0.12, 0.15, 0.20), "kl": (1, 0.3, 0.1)})
    M["kick_front"] = [(1, G), (3, add(G, pel=(0.10, 0, 0.04), pr=(3, 0, 0)), "io"), (5, kc, "io"), (7, kx, "out3"), (9, kxo, "lin"),
                       (11, kc, "io"), (13, kd, "io"), (15, ke, "io"), (17, add(G, pel=(0.06, 0, 0)), "io"), (19, G, "io"), (21, G, "io")]

    # ---------------------------------------------------- CHUTE FORTE v4 (19/12): "BOTE DA SOMBRA"
    # antes era um chute alto de perna de trás, em pé, como um "battement" de dançarino: não tem nada de ladrão.
    # agora: ele se ENCOLHE e dá um pulinho rasteiro para a frente (o pé de trás vem para baixo do corpo em 3
    # desenhos), recolhe o joelho da FRENTE (perna de perto, sempre visível, nunca atrás do corpo) e solta um chute
    # lateral de CALCANHAR quase na horizontal, na altura do peito, com o tronco deitando para trás numa linha só
    # cabeça-quadril-pé; o antebraço com a lâmina fica na frente da máscara. Depois pousa e o pé de trás volta ao lugar.
    # tempos iguais aos da v3 (ativo nos desenhos q5-q6, guarda no q12), para o corte do jogo não mudar.
    def arm_rel(P, side, off):
        Q = dict(P); H = H_of(Q); S = C(H["upperarm_" + side])
        Q["h" + side] = (round(S.x + off[0], 4), round(S.y + off[1], 4), round(S.z + off[2], 4)); return Q

    _HG = H_of(G)
    GOFF = {sd: tuple(G["h" + sd][i] - C(_HG["upperarm_" + sd])[i] for i in range(3)) for sd in "rl"}

    def guard_arms(P, dn=(0, 0, 0), df=(0, 0, 0)):
        """mãos na MESMA guarda da idle, relativas ao ombro (acompanham o tronco); dn/df = desvio da mão de perto/longe"""
        return arm_rel(arm_rel(P, "r", tuple(a + b for a, b in zip(GOFF["r"], dn))), "l", tuple(a + b for a, b in zip(GOFF["l"], df)))

    b1 = dict(G)    # encolhe, peso na frente, o pé de trás sai do chão
    b1.update({"pel": (0.03, 0.0, 0.70), "pr": (28, 20, 0), "ch": (6, 14, 0), "hd": (-6, -30, 0),
               "fl": (-0.20, 0.15, 0.15), "ftl": (-30, 30, 0), "tol": 30.0, "kl": (1.0, 0.35, 0.0), "kr": (1.0, -0.4, 0.3),
               "er": (-0.2, -0.6, -0.8), "el": (-0.4, 0.5, -0.7)})
    b1 = guard_arms(b1)
    b2 = dict(b1)   # no ar do pulinho: o pé de trás passa por baixo, o joelho da frente começa a subir
    b2.update({"pel": (0.08, 0.0, 0.72), "pr": (22, 6, 0), "ch": (4, 6, 0), "hd": (-6, -14, 0),
               "fl": (-0.06, 0.14, 0.16), "ftl": (-20, 10, 0), "tol": 15.0, "kl": (1.0, 0.3, 0.0),
               "fr": (0.32, -0.18, 0.24), "ftr": (-10, 20, 0), "kr": (1.0, -0.2, 0.6)})
    b2 = guard_arms(b2)
    b3 = dict(b2)   # pousa no pé de trás; joelho da frente no peito, calcanhar virado para o oponente
    b3.update({"pel": (0.11, 0.0, 0.70), "pr": (16, -8, 0), "ch": (2, 0, 0), "hd": (-6, 4, 0),
               "fl": (0.06, 0.15, 0.10), "ftl": (-30, 0, 0), "tol": 0.0, "kl": (1.0, 0.3, 0.3),
               "fr": (0.30, -0.17, 0.58), "ftr": (-10, -40, 0), "kr": (0.6, -0.1, 1.0)})
    b3 = guard_arms(b3, (0.0, -0.02, 0.05), (-0.02, 0, -0.02))
    b4 = dict(b3)   # o bote: perna inteira esticada quase na horizontal, tronco deita para trás
    b4.update({"pel": (0.14, 0.0, 0.70), "pr": (14, -38, 2), "ch": (0, -6, 0), "hd": (-6, 38, 0),
               "ftr": (-6, -70, 0), "kr": (0.0, -0.2, 1.0), "kl": (1.0, 0.3, 0.4), "twr": 0.0})
    b4 = leg_to(b4, "r", (0.93, -0.04, 0.36))
    b4 = guard_arms(b4, (0.10, -0.03, 0.12), (0.13, 0, 0.02))
    b4o = leg_to(b4, "r", (0.93, -0.04, 0.32), frac=0.97)
    b5 = dict(b3); b5.update({"pel": (0.13, 0.0, 0.70), "pr": (14, -18, 0), "hd": (-6, 16, 0), "fr": (0.34, -0.17, 0.56)})
    b5 = guard_arms(b5)
    b6 = dict(G)    # pousa o pé da frente no lugar; o de trás ainda embaixo do corpo
    b6.update({"pel": (0.10, 0.0, 0.72), "pr": (22, 14, 0), "fl": (0.04, 0.15, 0.10), "ftl": (-30, 10, 0), "tol": 10.0,
               "kl": (1.0, 0.3, 0.2)})
    b7 = dict(G); b7.update({"pel": (0.08, 0.0, 0.74), "fl": (-0.10, 0.15, 0.15), "ftl": (-30, 20, 0), "tol": 20.0})
    b8 = dict(G); b8.update({"pel": (0.04, 0.0, 0.75), "fl": (-0.24, 0.15, 0.11)})
    M["kick_round"] = [(1, G), (3, b1, "io"), (5, b2, "io"), (7, b3, "io"),
                       (9, b4, "out3"), (11, b4o, "lin"), (13, b5, "io"), (15, mix(b5, b6, 0.6), "io"),
                       (17, b6, "io"), (19, b7, "io"), (21, b8, "io"), (23, G, "io"), (27, G, "io")]

    # ---------------------------------------------------- reações
    hh = dict(G)     # soco no rosto: cabeça e tronco para trás, dobra na cintura, braços soltam
    hh.update({"pel": (-0.06, 0.0, 0.77), "pr": (20, -6, 0), "ch": (6, -18, 0), "hd": (-4, -26, 0),
               "hl": (0.18, 0.14, 1.32), "el": (-0.4, 0.6, -0.5), "hr": (0.26, -0.28, 1.18), "er": (-0.4, -0.6, -0.5),
               "fl": (-0.32, 0.15, 0.10)})
    M["hit_high"] = [(1, G), (3, mix(G, hh, 0.6), "out"), (5, hh, "out"), (7, add(hh, ch=(0, -3, 0)), "lin"), (10, mix(hh, G, 0.5), "io"), (13, G, "io")]
    hb = dict(G)     # golpe no corpo: dobra para a frente, mãos na barriga
    hb.update({"pel": (-0.08, 0.0, 0.72), "pr": (22, 22, 0), "ch": (6, 30, 0), "hd": (-4, 14, 0),
               "hl": (0.28, 0.04, 1.02), "el": (-0.4, 0.6, -0.6), "hr": (0.32, -0.18, 0.98), "er": (-0.3, -0.6, -0.7)})
    M["hit_low"] = [(1, G), (3, mix(G, hb, 0.55), "out"), (5, hb, "out"), (7, add(hb, ch=(0, 3, 0)), "lin"), (10, mix(hb, G, 0.5), "io"), (13, G, "io")]
    bk = dict(G)     # defesa: antebraços em pé na frente do rosto, de perfil, bacia recua
    bk.update({"pel": (-0.04, 0, 0.74), "pr": (20, 16, 0), "ch": (4, 12, 0), "hd": (-6, -18, 0),
               "hl": (0.30, 0.02, 1.40), "el": (0.2, 0.6, -1.0), "twl": 30.0,
               "hr": (0.36, -0.12, 1.32), "er": (0.2, -0.6, -1.0), "twr": -30.0})
    M["block"] = [(1, mix(G, bk, 0.4), "out"), (3, add(bk, pel=(-0.01, 0, 0)), "out"), (5, bk, "io")]

    # ---------------------------------------------------- agachado
    brc = add(CR, pel=(0, 0, -0.014), ch=(0, 3, 0), hr=(0, 0, -0.012), hl=(0, 0, -0.012), wr=(0, 0, 5))
    M["crouch"] = [(1, CR), (16, brc, "io"), (31, CR, "io")]
    M["crouch_down"] = [(1, mix(G, CR, 0.35)), (3, mix(G, CR, 0.8), "out"), (5, CR, "out")]
    cb = dict(CR)
    cb.update({"pel": (-0.06, 0, 0.43), "ch": (4, 18, 0), "hd": (-4, -30, 0),
               "hl": (0.28, 0.02, 1.08), "el": (0.2, 0.6, -1.0), "twl": 30.0,
               "hr": (0.34, -0.12, 1.00), "er": (0.2, -0.6, -1.0), "twr": -30.0})
    M["crouch_block"] = [(1, mix(CR, cb, 0.4), "out"), (3, add(cb, pel=(-0.01, 0, 0)), "out"), (5, cb, "io")]
    # soco agachado: mão de perto reta para a frente, curto (ativo q2)
    cpa = add(CR, pel=(0.03, 0, 0), ch=(-2, 0, 0), hl=(-0.08, 0.02, 0.02))
    cps = dict(CR)
    cps.update({"pel": (0.12, 0.0, 0.44), "pr": (30, 24, 0), "ch": (14, 14, 0), "hd": (-12, -26, 0),
                "fl": (-0.32, 0.16, 0.10), "el": (0.0, 0.4, -1.0), "twl": -50.0,
                "hr": (0.16, -0.28, 0.72), "er": (-0.6, -0.5, -0.4)})
    cps = arm_to(cps, "l", (1.0, -0.12, 0.02))
    cpx = arm_to(cps, "l", (1.0, -0.12, 0.0), frac=0.97)
    M["crouch_punch"] = [(1, CR), (3, cpa, "out"), (5, cps, "out3"), (7, cpx, "lin"), (10, mix(cps, CR, 0.55), "io"), (13, mix(cps, CR, 0.9), "io"), (15, CR, "io")]
    # rasteira: perna de perto longa e horizontal rente ao chão, corpo baixo, mão de longe no chão
    sw0 = dict(CR)
    sw0.update({"pel": (0.03, 0.0, 0.42), "pr": (18, 30, 0), "ch": (6, 22, 0), "hd": (-6, -34, 0),
                "fl": (-0.32, 0.18, 0.10), "ftl": (-25, 45, 0), "tol": 45.0, "kl": (1.0, 0.25, -0.3),
                "fr": (0.22, -0.22, 0.10), "ftr": (-10, 10, 0), "kr": (1.0, -0.4, 0.5),
                "hl": (0.36, 0.18, 0.46), "el": (-0.5, 0.6, 0.2), "fistl": 0.0, "clawl": 1.0,
                "hr": (0.34, -0.24, 0.78)})
    sw1 = dict(sw0)
    sw1.update({"pel": (0.20, 0.0, 0.40), "pr": (16, 34, 0), "ch": (6, 26, 0), "hd": (-4, -40, 0),
                "kr": (0.4, -0.3, 1.0), "ftr": (-6, -30, 0), "hr": (0.30, -0.26, 0.70)})
    sw1 = leg_to(sw1, "r", (1.0, -0.02, -0.40))
    sw1o = leg_to(sw1, "r", (1.0, -0.02, -0.41), frac=0.97)
    M["crouch_kick"] = [(1, CR), (3, mix(CR, sw0, 0.45), "io"), (5, sw0, "io"), (7, sw1, "out3"), (9, sw1o, "lin"),
                        (11, mix(sw1, sw0, 0.5), "io"), (14, sw0, "io"), (17, mix(sw0, CR, 0.75), "io"), (19, CR, "io")]

    # ---------------------------------------------------- pulo (o jogo faz a parábola): agacha, estica, encolhe, desce
    pre = add(G, pel=(0, 0, -0.06), ch=(0, 6, 0), hr=(0, 0, -0.05), hl=(0, 0, -0.05))
    up = dict(G)
    up.update({"pel": (0.0, 0.0, 1.04), "pr": (20, 0, 0), "ch": (6, 4, 0), "hd": (-4, -8, 0),
               "fr": (0.08, -0.18, 0.20), "ftr": (-8, 50, 0), "kr": (1, -0.1, 0), "tor": 0.0,
               "fl": (-0.14, 0.16, 0.24), "ftl": (-12, 55, 0), "kl": (1, 0.1, 0), "tol": 0.0,
               "hr": (0.36, -0.28, 1.40), "er": (-0.3, -0.6, -0.4), "hl": (0.24, 0.20, 1.48), "el": (-0.3, 0.6, -0.4)})
    land = dict(G)
    land.update({"pel": (0.0, 0.0, 0.92), "pr": (22, 12, 0), "ch": (8, 12, 0), "hd": (-6, -20, 0),
                 "fr": (0.22, -0.20, 0.24), "ftr": (-10, 20, 0), "kr": (1, -0.2, 0.2),
                 "fl": (-0.18, 0.16, 0.26), "ftl": (-20, 30, 0), "kl": (1, 0.2, 0.1),
                 "hr": (0.42, -0.24, 1.24), "hl": (0.32, 0.10, 1.36)})
    M["jump"] = [(1, pre), (3, up, "out"), (7, mix(up, TUCK, 0.6), "io"), (11, TUCK, "out"),
                 (17, add(TUCK, fr=(0, 0, 0.02), fl=(0, 0, 0.02)), "io"), (23, mix(TUCK, land, 0.7), "io"), (27, land, "out"), (29, land, "lin")]
    # chute no ar: perna de perto esticada para frente-baixo, corpo compacto (a outra perna dobrada)
    jc = dict(TUCK); jc.update({"fr": (0.30, -0.18, 0.66), "kr": (1, -0.1, 0.8), "pr": (24, 14, 0), "ch": (6, 12, 0)})
    jk = dict(TUCK)
    jk.update({"pr": (26, -6, 0), "ch": (4, 4, 0), "hd": (-6, -8, 0), "ftr": (-10, 30, 0), "kr": (0.2, -0.1, 1),
               "fl": (-0.02, 0.18, 0.56), "kl": (1, 0.1, 0.6),
               "hl": (0.30, 0.16, 1.34), "el": (-0.3, 0.6, -0.6), "hr": (0.14, -0.30, 1.18), "er": (-0.5, -0.6, -0.4)})
    jk = leg_to(jk, "r", (1.0, -0.03, -0.42))
    M["jump_kick"] = [(1, TUCK), (3, jc, "out"), (5, jk, "out3"), (9, leg_to(jk, "r", (1.0, -0.03, -0.44), frac=0.975), "lin"), (15, jk, "io")]
    # soco no ar: mão de perto reta para frente-baixo, corpo compacto
    jpa = add(TUCK, hr=(-0.08, 0, 0.06), ch=(2, 0, 0))
    jp = dict(TUCK)
    jp.update({"pr": (16, 22, 0), "ch": (0, 14, 0), "hd": (6, -24, 0), "er": (0.0, -0.4, -1.0), "twr": -20.0,
               "hl": (0.26, 0.08, 1.14)})
    jp = arm_to(jp, "r", (1.0, 0.03, -0.28))
    M["jump_punch"] = [(1, TUCK), (3, jpa, "out"), (5, jp, "out3"), (8, arm_to(jp, "r", (1.0, 0.03, -0.30), frac=0.975), "lin"), (13, jp, "io")]

    # ---------------------------------------------------- ESPECIAL: Passo do Ladrão (afunda na sombra, surge e estoca)
    # q0-q2 puxa o manto e afunda; q4-q7 vira poça (escala do Root, mãos e pés juntos); "lancar" no q7, como antes;
    # q8-q10 surge baixo com a lâmina recolhida; q10-q12 ESTOCADA: braço de perto todo esticado à frente na altura
    # do peito, passo longo, bacia baixa; q13-q19 recupera para a guarda.
    sa = dict(G)
    sa.update({"pel": (-0.03, 0.0, 0.68), "pr": (22, 22, 0), "ch": (6, 20, 0), "hd": (-4, -26, 0),
               "hl": (0.24, -0.06, 1.12), "el": (-0.3, 0.6, -0.8), "hr": (0.22, 0.04, 1.08), "er": (-0.3, -0.6, -0.8),
               "twl": 40.0, "twr": -30.0})
    sb = dict(sa)
    sb.update({"pel": (-0.02, 0.0, 0.44), "pr": (22, 36, 0), "ch": (6, 28, 0), "hd": (-2, -30, 0),
               "fr": (0.22, -0.18, 0.075), "kr": (1, -0.3, 0.4), "fl": (-0.22, 0.16, 0.10), "kl": (1, 0.2, 0.2),
               "hl": (0.24, -0.04, 0.66), "hr": (0.26, 0.04, 0.62)})
    so = dict(CR)
    so.update({"pel": (0.00, 0.0, 0.46), "pr": (18, 26, 0), "ch": (2, 20, 0), "hd": (-4, -34, 0),
               "hr": (0.06, -0.26, 0.78), "er": (-0.6, -0.5, -0.3), "twr": 0.0,
               "hl": (0.30, 0.10, 0.92)})
    sx = dict(G)
    sx.update({"pel": (0.20, 0.0, 0.62), "pr": (14, 16, 0), "ch": (0, 6, 0), "hd": (6, -14, 0),
               "fr": (0.56, -0.19, 0.075), "kr": (1, -0.3, 0.3), "ftr": (-6, 0, 0),
               "fl": (-0.30, 0.15, 0.10), "ftl": (-35, 40, 0), "tol": 40.0,
               "er": (0.0, -0.4, -1.0), "twr": -20.0,
               "hl": (0.0, 0.20, 1.10), "el": (-0.6, 0.6, -0.3)})
    sx = arm_to(sx, "r", (1.0, 0.02, -0.02))
    sxo = arm_to(sx, "r", (1.0, 0.02, -0.04), frac=0.975)
    M["special"] = [(1, G), (5, sa, "io"), (9, add(sa, pel=(0, 0, -0.06)), "io"), (13, sb, "in"), (15, add(sb, pel=(0, 0, -0.02)), "lin"),
                    (17, so, "lin"), (19, add(so, pel=(0.04, 0, 0.03)), "out"), (21, sx, "out3"), (23, sxo, "lin"), (25, sx, "lin"),
                    (29, mix(sx, G, 0.45), "io"), (34, mix(sx, G, 0.85), "io"), (39, G, "io")]

    # ---------------------------------------------------- intro: sobe da poça, pose forte (lâminas abertas), guarda
    i0 = dict(sb); i0.update({"pel": (-0.02, 0.0, 0.42)})
    i1 = dict(CR); i1.update({"hd": (-6, -14, 0), "ch": (6, 26, 0)})
    i2 = dict(G); i2.update({"pel": (0.0, 0.0, 0.84), "pr": (24, 4, 0), "ch": (6, 0, 0), "hd": (-6, -6, 0),
                             "hl": (0.10, 0.36, 1.06), "el": (-0.5, 0.6, -0.3), "hr": (0.24, -0.44, 1.02), "er": (-0.5, -0.6, -0.3),
                             "twl": 50.0, "twr": -50.0})
    M["intro"] = [(1, i0), (7, add(i0, pel=(0, 0, 0.02)), "io"), (13, i1, "io"), (21, i2, "lin"),
                  (25, add(i2, hl=(0.02, 0.02, 0.02), hr=(0.02, -0.02, 0.02)), "io"), (31, mix(i2, G, 0.7), "io"), (35, G, "io")]

    # ---------------------------------------------------- vitória: endireita, gira a adaga erguida, recolhe na sombra
    v0 = dict(G); v0.update({"pel": (-0.02, 0.0, 0.88), "pr": (22, 4, 0), "ch": (4, 0, 0), "hd": (-4, -4, 0),
                             "fr": (0.18, -0.17, 0.075), "fl": (-0.18, 0.14, 0.08), "ftl": (-20, 10, 0), "tol": 10.0,
                             "hr": (0.24, -0.26, 1.46), "er": (-0.3, -0.7, -0.4),
                             "hl": (-0.04, 0.24, 1.00), "el": (-0.5, 0.5, -0.4)})
    v1 = add(v0, hr=(0.04, 0.0, 0.06), hd=(0, -8, 0))
    v2 = dict(v0); v2.update({"pel": (-0.04, 0.0, 0.64), "pr": (22, 22, 0), "ch": (4, 18, 0), "hd": (-2, -24, 0),
                              "fr": (0.24, -0.19, 0.075), "fl": (-0.24, 0.16, 0.10), "ftl": (-25, 35, 0), "tol": 35.0,
                              "hr": (0.20, 0.04, 1.08), "er": (-0.3, -0.6, -0.8), "hl": (0.24, -0.08, 1.10),
                              "el": (-0.3, 0.6, -0.8), "twl": 40.0, "twr": -30.0})
    M["victory"] = [(1, G), (9, v0, "io"), (13, v1, "io"), (25, add(v1, hr=(0.0, 0.0, 0.02)), "io"), (31, v0, "io"),
                    (39, v2, "io"), (49, add(v2, pel=(0, 0, -0.02)), "io")]

    # ---------------------------------------------------- queda (arco para trás, deita de costas) e levantar
    k0 = dict(hh)
    k1 = dict(G); k1.update({"pel": (-0.18, 0.0, 0.80), "pr": (14, -34, 0), "ch": (2, -18, 0), "hd": (-2, -10, 0),
                             "fr": (0.20, -0.19, 0.26), "kr": (1, -0.3, 0.3), "ftr": (-10, -10, 0),
                             "fl": (-0.10, 0.15, 0.24), "kl": (1, 0.3, 0.3), "ftl": (-10, -10, 0), "tol": 0.0,
                             "hl": (0.02, 0.30, 1.44), "el": (-0.5, 0.6, 0.3), "hr": (0.12, -0.36, 1.40), "er": (-0.5, -0.6, 0.3)})
    k2 = dict(k1); k2.update({"pel": (-0.40, 0.0, 0.56), "pr": (12, -62, 0), "ch": (2, -12, 0), "hd": (-2, 4, 0),
                              "fr": (0.12, -0.19, 0.42), "fl": (-0.04, 0.15, 0.50), "kr": (0.6, -0.3, 0.8), "kl": (0.6, 0.3, 0.8),
                              "hl": (-0.50, 0.36, 1.00), "hr": (-0.40, -0.40, 0.96)})
    k3 = dict(k2); k3.update({"pel": (-0.62, 0.0, 0.20), "pr": (10, -86, 0), "ch": (2, -4, 0), "hd": (-2, 10, 0),
                              "fr": (-0.02, -0.19, 0.46), "fl": (-0.16, 0.15, 0.40), "kr": (0.2, -0.3, 1.0), "kl": (0.2, 0.3, 1.0),
                              "ftr": (-10, -60, 0), "ftl": (-10, -60, 0),
                              "hl": (-0.86, 0.40, 0.30), "hr": (-0.80, -0.42, 0.26)})
    k4 = dict(k3); k4.update({"pel": (-0.66, 0.0, 0.16), "pr": (10, -90, 0), "ch": (2, 0, 0), "hd": (-2, 6, 0),
                              "fr": (0.12, -0.19, 0.18), "fl": (0.04, 0.15, 0.14), "kr": (0.4, -0.3, 1.0), "kl": (0.4, 0.3, 1.0),
                              "ftr": (-10, -20, 0), "ftl": (-10, -20, 0),
                              "hl": (-0.70, 0.42, 0.10), "hr": (-0.60, -0.44, 0.10)})
    k5 = dict(k4); k5.update({"fr": (0.20, -0.19, 0.10), "fl": (0.16, 0.15, 0.08), "kr": (0.6, -0.3, 1.0), "kl": (0.6, 0.3, 1.0),
                              "ftr": (-10, 0, 0), "ftl": (-10, 0, 0), "hl": (-0.56, 0.44, 0.06), "hr": (-0.46, -0.46, 0.06)})
    M["knockdown"] = [(1, k0), (5, k1, "out"), (9, k2, "lin"), (13, k3, "in"), (15, add(k4, pel=(0, 0, 0.04)), "out"),
                      (19, k4, "io"), (25, k5, "io"), (31, k5, "lin")]
    # levantar em 4 desenhos: senta (apoio na mão de longe), ajoelha, sobe agachado, guarda
    DX = -0.50
    g1 = dict(k5); g1.update({"pel": (-0.56, 0.0, 0.18), "pr": (12, -40, 0), "ch": (4, 20, 0), "hd": (-4, -10, 0),
                              "fr": (-0.10, -0.19, 0.08), "kr": (1, -0.3, 0.6), "fl": (-0.18, 0.15, 0.08), "kl": (1, 0.3, 0.6),
                              "ftr": (-10, 0, 0), "ftl": (-10, 0, 0),
                              "hl": (-0.80, 0.30, 0.06), "el": (-0.6, 0.6, 0.0), "fistl": 0.0, "clawl": 1.0,
                              "hr": (-0.40, -0.40, 0.36), "er": (-0.3, -0.6, -0.6)})
    g2 = dict(CR); g2.update({"pel": (DX - 0.06, 0.0, 0.38), "pr": (24, 20, 0), "ch": (6, 22, 0), "hd": (-6, -26, 0),
                              "fr": (DX + 0.28, -0.20, 0.075), "fl": (DX - 0.36, 0.16, 0.10), "ftl": (-25, 60, 0), "tol": 60.0,
                              "kl": (1.0, 0.2, -0.8),
                              "hl": (DX + 0.02, 0.20, 0.06), "el": (-0.5, 0.6, 0.2), "fistl": 0.0, "clawl": 1.0,
                              "hr": (DX + 0.36, -0.22, 0.76)})
    g3 = dict(CR); g3.update({"pel": (DX - 0.03, 0.0, 0.48)})
    for k in ("fr", "fl", "hr", "hl"):
        f, l, u = CR[k]; g3[k] = (f + DX, l, u)
    g4 = dict(G)
    for k in ("pel", "fr", "fl", "hr", "hl"):
        f, l, u = G[k]; g4[k] = (f + DX, l, u)
    M["getup"] = [(1, k5), (5, g1, "io"), (11, g2, "io"), (17, g3, "io"), (23, mix(g3, g4, 0.75), "io"), (29, g4, "io")]
    return M


# ============================================================== andar: ciclo de 6 desenhos (15 q), guarda mantida
def walk_extra(back):
    A, LIFT, DUTY = 0.12, 0.07, 0.6
    def ease(q): return q * q * (3 - 2 * q)
    def foot(p):
        if p < DUTY:
            return 1 - 2 * (p / DUTY), 0.0, 0.0
        q = (p - DUTY) / (1 - DUTY)
        return -1 + 2 * ease(q), LIFT * math.sin(math.pi * q), q
    def ex(f, P):
        ph = ((f - 1) / 30.0)
        if back: ph = -ph
        P = dict(P)
        for key, o, ft, base_ft in (("fr", 0.0, "ftr", G["ftr"]), ("fl", 0.5, "ftl", G["ftl"])):
            s, lift, q = foot((ph + o) % 1.0)
            f0, l0, u0 = G[key]
            P[key] = (f0 + A * s, l0, u0 + lift)
            if lift > 0:
                P[ft] = (base_ft[0], base_ft[1] + 16 * math.sin(math.pi * q), base_ft[2])
        bob = math.cos(4 * math.pi * ph)
        f, l, u = G["pel"]; P["pel"] = (f, l, u - 0.016 * (1 + bob) / 2)
        sw = math.sin(2 * math.pi * ph)
        P["pr"] = (G["pr"][0] + 3 * sw, G["pr"][1], G["pr"][2])
        P["ch"] = (G["ch"][0] - 3 * sw, G["ch"][1] + 2 * (1 + bob) / 2, G["ch"][2])
        hf, hl_, hu = G["hr"]; P["hr"] = (hf + 0.02 * sw, hl_, hu - 0.012 * (1 + bob) / 2)
        hf, hl_, hu = G["hl"]; P["hl"] = (hf - 0.015 * sw, hl_, hu - 0.010 * (1 + bob) / 2)
        return P
    return ex


# ============================================================== chaves extras: escala do Root (poça) e adaga
def key_bone_scale(act, bone, fn):
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    pb = arm.pose.bones[bone]
    n = int(round(act.frame_range[1]))
    for f in range(1, n + 1):
        pb.scale = fn(f)
        pb.keyframe_insert("scale", frame=f, group=bone)


def key_bone_rot(act, bone, fn):
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    pb = arm.pose.bones[bone]; pb.rotation_mode = "QUATERNION"
    n = int(round(act.frame_range[1]))
    prev = None
    for f in range(1, n + 1):
        q = fn(f)
        if prev is not None and q.dot(prev) < 0: q = -q
        prev = q
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=f, group=bone)


BACK_W = Vector((0, 1, 0))   # para trás do personagem (ele olha para -Y)


def cape_dynamics(act, loop=False, vel_extra=(0, 0, 0), back=0.07):
    """capa (capa_1 -> capa_2): mola amortecida com gravidade e arrasto do quadril (atraso) + viés para trás, para
    ela nunca fechar numa faixa reta atrás do corpo; o chão é limite. Chaves em todos os quadros."""
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    n = int(round(act.frame_range[1])); frames = list(range(1, n + 1))
    down = Vector((0, 0, -1)); ve = Vector(vel_extra)
    for bn, g, k, c, bw in (("capa_1", 0.50, 0.30, 0.50, back), ("capa_2", 0.62, 0.26, 0.46, back * 0.8)):
        pb = arm.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
        rel = pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local
        som = bpy.data.objects["Thallow_Sombra"]; gi = som.vertex_groups[bn].index
        mli = pb.bone.matrix_local.inverted(); smp = []
        for vv in som.data.vertices:
            for gg in vv.groups:
                if gg.group == gi and gg.weight > 0.6: smp.append(mli @ (som.matrix_world @ vv.co)); break
        smp = np.array([tuple(x) for x in smp[::max(1, len(smp) // 400)]])
        d = None; v = Vector((0, 0, 0)); hp = None; hv = Vector((0, 0, 0)); out = {}
        for pas in range(2 if loop else 1):
            for f in frames:
                sc.frame_set(f)
                M = pb.parent.matrix @ rel
                wr = M.col[1].xyz.normalized()
                hip = arm.pose.bones["pelvis"].head.copy()
                vel = (hip - hp) if hp is not None else Vector((0, 0, 0)); vel += ve
                acc_h = vel - hv; hv = vel; hp = hip
                tgt = (wr * (1 - g) + down * g + BACK_W * bw - vel * 2.2 - acc_h * 3.0).normalized()
                if d is None: d = tgt.copy()
                v = v + (tgt - d) * k - v * c
                d = (d + v).normalized()
                R = M.to_quaternion().normalized()
                qw = wr.rotation_difference(d)
                ql = R.inverted() @ qw @ R
                Mn = np.array(M)
                def zlow(q):
                    Mq = Mn @ np.array(q.to_matrix().to_4x4())
                    return float((smp @ Mq[2, :3] + Mq[2, 3]).min())
                if zlow(ql) < 0.02:
                    best = None
                    for st in range(1, 37):
                        for sg in (1, -1):
                            q2 = ql @ Quaternion((1, 0, 0), sg * st * math.radians(5))
                            if zlow(q2) >= 0.02: best = q2; break
                        if best is not None: break
                    if best is not None:
                        ql = best; d = (R @ ql @ Vector((0, 1, 0))).normalized(); v *= 0.3
                out[f] = ql
        prev = None
        for f in frames:
            q = out[f]
            if prev is not None and q.dot(prev) < 0: q = -q
            prev = q; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group=bn)


def smooth01(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


SPECIAL_LANCAR_SRC = 15
SPECIAL_REAPARECE_SRC = 17
HIDE = (0.0005, 0.0005, 0.0005)


def puddle_special(f):
    if f <= 15:
        t = smooth01(8, 15, f); z = 1 - 0.97 * t; xy = 1 + 0.55 * t
    else:
        t = smooth01(16, 22, f); z = 0.06 + 0.94 * t; xy = 1.5 - 0.5 * t
    return (xy, xy, z)


def puddle_intro(f):
    t = smooth01(1, 14, f)
    return (1.5 - 0.5 * t, 1.5 - 0.5 * t, 0.05 + 0.95 * t)


# ============================================================== fiapos da capa: engrossa as pontas finas
def thicken_wisps():
    """as pontas (fiapos) da capa/manto são tubos de 397 vértices que afinam abaixo de 1 px na tela de 480x270
    e viravam um traço solto separado por 1 px. Engrossa cada fiapo em volta do próprio eixo: raio x1,6 e no
    mínimo 1,4 cm (~0,9 px de raio = ~2 px de largura)."""
    o = bpy.data.objects["Thallow_Sombra"]; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen = np.zeros(len(bm.verts), bool); isl = []
    for v in bm.verts:
        if seen[v.index]: continue
        st = [v]; seen[v.index] = True; comp = []
        while st:
            a = st.pop(); comp.append(a.index)
            for e in a.link_edges:
                b = e.other_vert(a)
                if not seen[b.index]: seen[b.index] = True; st.append(b)
        isl.append(comp)
    bm.free()
    V = np.array([tuple(v.co) for v in me.vertices])
    corpo = np.concatenate([np.array(c) for c in isl if len(c) > 600]); Kc = V[corpo]
    nw = 0; ncola = 0
    for c in isl:
        if len(c) > 600: continue
        # cola a raiz do fiapo no pano: havia um vão de 2-3 cm (1-2 px) que virava "pedaço solto" na tela
        P = V[c]; m = P.mean(0); _, _, vt = np.linalg.svd(P - m); t = (P - m) @ vt[0]
        best = None
        for e in (P[t.argmin()], P[t.argmax()]):
            dd = np.linalg.norm(Kc - e, axis=1); j = dd.argmin()
            if best is None or dd[j] < best[0]: best = (dd[j], Kc[j] - e)
        if 0.004 < best[0] < 0.07:
            mv = best[1] * (1 + 0.020 / best[0])     # encosta e entra 2 cm no pano
            V[c] = V[c] + mv; ncola += 1
        P = V[c]; m = P.mean(0); _, _, vt = np.linalg.svd(P - m); ax = vt[0]
        t = (P - m) @ ax
        # centro local por fatia ao longo do eixo (o fiapo é curvo)
        nb = 10; edges = np.linspace(t.min(), t.max() + 1e-9, nb + 1)
        cent = np.zeros_like(P)
        for a, b in zip(edges, edges[1:]):
            sel = (t >= a) & (t < b)
            if sel.any(): cent[sel] = P[sel].mean(0)
        dv = P - cent
        dv -= np.outer(dv @ ax, ax)
        r = np.linalg.norm(dv, axis=1) + 1e-9
        k = np.clip(np.maximum(1.6, 0.014 / r), 1.0, 4.0)
        V[c] = cent + np.outer(dv @ ax, ax) * 0 + (P - cent) - dv + dv * k[:, None]
        nw += 1
    me.vertices.foreach_set("co", V.ravel()); me.update()
    print("FIAPOS engrossados:", nw, "colados:", ncola)


def probe():
    M = moves()
    for name, bone, fr in (("jab", "hand_r", 5), ("cross", "hand_l", 9), ("kick_front", "foot_l", 7),
                           ("kick_round", "foot_l", 9), ("crouch_punch", "hand_l", 5), ("crouch_kick", "foot_r", 7)):
        if name not in M: continue
        P = K.sample(K.expand(M[name]), fr)
        H = H_of(P); v = C(H[bone])
        print("PROBE %-12s %-7s f=%.2f u=%.2f  pel_f=%.2f" % (name, bone, v.x, v.z, P["pel"][0]))


def main():
    if "--probe" in ARGS:
        probe(); return
    thicken_wisps()
    M = moves()
    LOOP = {"idle", "walk_fwd", "walk_back", "crouch"}
    done = []
    for name, keys in M.items():
        if ONLY and name not in ONLY: continue
        extra = None
        if name == "walk_fwd": extra = walk_extra(False)
        if name == "walk_back": extra = walk_extra(True)
        old = bpy.data.actions.get(name)
        if old: bpy.data.actions.remove(old)
        act = K.make_action(rig, name, keys, extra=extra, trim=1 if name in LOOP else 0)
        done.append(name)
    for name in done:
        act = bpy.data.actions[name]
        for k in list(act.keys()): del act[k]
        if name == "victory":
            key_bone_scale(act, "adaga", lambda f: (1, 1, 1) if 7 <= f <= 33 else HIDE)
            def spin(f):
                if f < 9 or f > 31: return Quaternion()
                t = (f - 9) / 22.0
                return Quaternion((0, 1, 0), 3 * 2 * math.pi * (t * t * (3 - 2 * t)))
            key_bone_rot(act, "adaga", spin)
        else:
            key_bone_scale(act, "adaga", lambda f: HIDE)
        key_bone_scale(act, "Root", (puddle_special if name == "special" else puddle_intro if name == "intro"
                                     else (lambda f: (1, 1, 1))))
        if name == "special":
            act["evento"] = {"lancar": (SPECIAL_LANCAR_SRC - 1) // 2, "reaparece": (SPECIAL_REAPARECE_SRC - 1) // 2}
        if name == "getup":
            act["origem_de"] = "knockdown"
        if name.startswith("jump"):
            act["chao"] = "livre"
        cape_dynamics(act, loop=name in LOOP,
                      vel_extra={"walk_fwd": (0, -0.012, 0), "walk_back": (0, 0.008, 0)}.get(name, (0, 0, 0)))
        act.use_fake_user = True
        print("ACT", name, tuple(act.frame_range), dict(act.items()) if act.keys() else "")
    arm.animation_data.action = None
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=OUTF)
    print("THALLOW_V4 OK", OUTF, sorted(a.name for a in bpy.data.actions))


main()
