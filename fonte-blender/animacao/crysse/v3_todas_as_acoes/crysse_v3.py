"""Crysse — 3a passada (18/12): poses-chave refeitas do zero nas 23 ações, pela lógica de movimento das folhas
de referência (contagem de desenhos, antecipação, extensão total, peso, leitura de perfil).

uso: ~/bvenv/bin/python crysse_v3.py [-- acao1 acao2 ...] [--check]
Base: /root/blends6/out/crysse/anim.blend (só leitura). Salva /root/anim3/crysse/anim_v3.blend.
Infra (IK de 2 ossos, glaive, interpolação) vem do crysse_anim.py original (_core.py, cópia sem mudança).
Regras desta passada:
  - nada de camada por cima das chaves antigas: cada ação é reconstruída só destas tabelas;
  - escala 1,0 em todos os ossos e quadros (ice = 1,0 sempre: os cristais não crescem mais na intro/especial);
  - chaves nos quadros ímpares (= desenhos do jogo); a glaive gira no máximo ~35° por desenho fora do ativo;
  - mão livre (esquerda, lado longe da câmera) sempre na frente do peito ou à frente do corpo, nunca atrás;
  - tronco com os ombros sempre em 3/4 (yaw do peito entre ~22 e ~48), nada gira de frente/de costas;
  - pé de apoio fixo, bacia em rampas de 2-3 quadros; guarda idêntica no 1o/último desenho de quem parte dela.
"""
import sys, os, math, json
import bpy
from mathutils import Vector, Quaternion, Matrix

HERE = "/root/anim3/crysse/"
SRC = "/root/blends6/out/crysse/anim.blend"
OUTBL = HERE + "anim_v3.blend"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CHECK_ONLY = "--check" in argv
argv = [a for a in argv if not a.startswith("--")]
ONLY = argv
src = OUTBL if (ONLY or CHECK_ONLY) and os.path.exists(OUTBL) else SRC
bpy.ops.wm.open_mainfile(filepath=src)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
arm.animation_data_create()
for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
BN = arm.data.bones
ORDER = [b.name for b in BN]
PAR = {b.name: (b.parent.name if b.parent else None) for b in BN}
R0 = {b.name: b.matrix_local.to_quaternion() for b in BN}
H0 = {b.name: b.head_local.copy() for b in BN}
D0 = {b.name: (b.tail_local - b.head_local).normalized() for b in BN}
REL = {n: (R0[PAR[n]].inverted() @ R0[n]) if PAR[n] else R0[n] for n in ORDER}
L_UA = (H0["lowerarm_l"] - H0["upperarm_l"]).length
L_FA = (H0["hand_l"] - H0["lowerarm_l"]).length
L_TH = (H0["calf_l"] - H0["thigh_l"]).length
L_CF = (H0["foot_l"] - H0["calf_l"]).length
CRYS = [n for n in ORDER if n.startswith("crys_")]
# glaive.json do build não está mais em disco: refaz G0/S0/N0 do mesmo jeito que crysse_build.py (ossos em repouso)
H_R = H0["hand_r"]; mid_r = H0["middle_01_r"]; idx_r = H0["index_01_r"]; pk_r = H0["pinky_01_r"]
hdir = (mid_r - H_R).normalized()
S0 = (idx_r - pk_r); S0 = (S0 - hdir * S0.dot(hdir)).normalized()
N0 = hdir.cross(S0).normalized()
G0 = (H_R + mid_r) / 2 + hdir * 0.025
U_BUTT, U_TIP = -0.46, 1.03
exec(open(HERE + "_core.py").read())


def expand(keys):
    """(3a passada) cada chave com "hip" é uma pose COMPLETA: nada da chave anterior vaza (ext_*, lext_*, lg)."""
    out, cur = [], {}
    for f, d, e in keys:
        if "hip" in d: cur = dict(d)
        else:
            cur = dict(cur); cur.update(d)
            if "lg" not in d and "hand_l" in d: cur.pop("lg", None)
        out.append((f, cur, e))
    return out

# confere a glaive reconstruída contra a malha em repouso (ponta e pé do bastão)
_gl = bpy.data.objects["Glaive"]
_vs = [_gl.matrix_world @ v.co for v in _gl.data.vertices] if not _gl.parent or _gl.parent_type == "OBJECT" else []
if _vs:
    _u = [(v - G0).dot(S0) for v in _vs]
    print("GLAIVE malha u: %.3f .. %.3f (esperado %.2f .. %.2f)" % (min(_u), max(_u), U_BUTT, U_TIP))


# ============================================================ poses-base (novas)
def stance(**kw):
    """guarda: de perfil em 3/4 (peito 30°), pé direito (perto da câmera) à frente, base 0,45 m, joelhos soltos;
    glaive na mão direita em diagonal para a frente/cima (lança), mão esquerda aberta na frente do queixo, no meio
    do corpo (x ~0) para ler por cima do peito e não sumir atrás dele."""
    P = dict(hip=V(-0.01, 0.0, 0.915), pel=(25, 3, 0), chest=(30, 3, 0), head=(14, -3, 0),
             hand_r=V(0.20, -0.22, 1.09), elb_r=V(-0.3, -0.6, -1), stf=V(0.80, 0, 0.60),
             hand_l=V(0.33, 0.02, 1.30), elb_l=V(-0.3, 0.4, -1), grip_l="spread", wrist_l=(0, -40, 0),
             foot_l=V(-0.23, 0.14, 0.075), knee_l=V(1, 0.3, 0), toe_l=V(0.66, 0.50, -0.45),
             foot_r=V(0.22, -0.13, 0.075), knee_r=V(1, -0.15, 0), toe_r=V(0.9, -0.15, -0.45),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    P.update(kw); return P


def crouch_pose(**kw):
    """agachada compacta: bacia baixa, joelho da frente sobre o pé, pé de trás na bola; glaive a 35° à frente,
    mão livre no queixo."""
    P = dict(hip=V(-0.03, 0.0, 0.56), pel=(24, 22, 0), chest=(30, 20, 0), head=(12, -16, 0),
             hand_r=V(0.22, -0.24, 0.84), elb_r=V(-0.3, -0.6, -1), stf=V(0.82, 0, 0.57),
             hand_l=V(0.30, 0.02, 0.98), elb_l=V(-0.3, 0.4, -1), grip_l="spread", wrist_l=(0, -40, 0),
             foot_l=V(-0.27, 0.16, 0.075), knee_l=V(1, 0.35, 0.3), toe_l=V(0.62, 0.50, -0.55),
             foot_r=V(0.24, -0.16, 0.075), knee_r=V(1, -0.25, 0.25), toe_r=V(0.9, -0.15, -0.45),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    P.update(kw); return P


def air_pose(**kw):
    """no ar compacta: joelhos encolhidos, glaive a 45°, mão livre no peito."""
    P = dict(hip=V(0.0, 0.0, 1.00), pel=(24, 14, 0), chest=(30, 16, 0), head=(12, -12, 0),
             hand_r=V(0.18, -0.24, 1.12), elb_r=V(-0.3, -0.6, -1), stf=V(0.70, 0, 0.71),
             hand_l=V(0.28, 0.02, 1.22), elb_l=V(-0.3, 0.4, -1), grip_l="spread", wrist_l=(0, -30, 0),
             foot_l=V(-0.14, 0.14, 0.66), knee_l=V(1, 0.15, 0.6), toe_l=V(0.2, 0.1, -0.97),
             foot_r=V(0.04, -0.14, 0.60), knee_r=V(1, -0.1, 0.6), toe_r=V(0.3, -0.1, -0.95),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    P.update(kw); return P


def lying_pose(**kw):
    """deitada de costas (cabeça para trás), glaive no chão ao longo do corpo, do lado da câmera."""
    P = dict(hip=V(-0.10, 0.0, 0.17), pel=(0, -86, 0, 18), chest=(0, -88, 0, 22), head=(0, -70, 0, 30),
             hand_l=V(-0.50, 0.30, 0.12), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.30, -0.48, 0.11), elb_r=V(0, -0.6, -0.4),
             stf=V(1.0, -0.12, -0.04), grip_l="claw",
             foot_l=V(0.84, 0.16, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.25, 0.9),
             foot_r=V(0.76, -0.22, 0.12), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    P.update(kw); return P


def D(deg, x=0.0):
    """direção da glaive no plano da tela: deg = elevação (0 = à frente, 90 = para cima, 180 = para trás)."""
    a = math.radians(deg)
    return V(math.cos(a), x, math.sin(a))


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


def osc(f, n, ph=0.0):
    return math.sin(2 * math.pi * ((f - 1) / n + ph))


# ============================================================ em pé: guarda e andar
@act
def idle():
    base = stance()
    def breath(f, P):
        s = osc(f, 24); c = osc(f, 24, 0.25) - 1.0          # c = 0 no quadro 1: o 1o desenho é a guarda exata
        P = dict(P)
        P["hip"] = P["hip"] + V(0, 0, 0.012 * s)
        ch = list(P["chest"]); ch[1] += 1.5 * s; P["chest"] = tuple(ch)
        P["hand_r"] = P["hand_r"] + V(0.004 * c, 0, 0.012 * s)
        P["hand_l"] = P["hand_l"] + V(0.008 * c, 0, 0.014 * s)
        return P
    return build("idle", [(1, base, "l"), (25, base, "l")], loop=True, offset=breath, props={"loop": True})


def walk(name, sign):
    """ciclo de 6 desenhos por passo (12 no ciclo), guarda mantida, joelho sobe no balanço, bacia sobe e desce."""
    base = stance()
    n = 24; A = 0.12
    def gait(f, P):
        ph = ((f - 1) % n) / n
        P = dict(P)
        for foot, off in (("foot_r", 0.0), ("foot_l", 0.5)):
            q = (ph + off) % 1.0
            if q < 0.5:                        # apoio: o pé fica e o corpo passa por cima (andar no lugar)
                u = q / 0.5; dx = A * (0.5 - u); lift = 0.0
            else:                              # balanço: volta erguendo o joelho
                u = (q - 0.5) / 0.5; e = u * u * (3 - 2 * u); dx = A * (-0.5 + e); lift = 0.10 * math.sin(math.pi * u)
            P[foot] = P[foot] + V(dx * sign, 0, lift)
        P["hip"] = P["hip"] + V(0.0, 0, -0.018 * (0.5 + 0.5 * math.cos(4 * math.pi * ph)) + 0.009)
        s = math.sin(2 * math.pi * ph)
        P["hand_r"] = P["hand_r"] + V(0.012 * s, 0, 0.008 * math.cos(4 * math.pi * ph))
        P["hand_l"] = P["hand_l"] + V(-0.012 * s, 0, 0.008 * math.cos(4 * math.pi * ph))
        pl = list(P["pel"]); pl[0] += 3 * s; P["pel"] = tuple(pl)
        ch = list(P["chest"]); ch[1] += 3 * sign; P["chest"] = tuple(ch)
        return P
    return build(name, [(1, base, "l"), (n + 1, base, "l")], loop=True, offset=gait, props={"loop": True})


@act
def walk_fwd(): return walk("walk_fwd", 1)


@act
def walk_back(): return walk("walk_back", -1)


def _mixp(A, B, t):
    out = {}
    for k in set(A) | set(B):
        a = A.get(k, B.get(k)); b = B.get(k, a)
        out[k] = slerp_dir(a, b, t) if k == "stf" else lerp_val(a, b, t)
    return out


# ============================================================ socos
@act
def jab():
    """Soco de Geada (fraco, 7 desenhos): guarda -> punho recua um palmo -> punho TOTALMENTE esticado na altura
    do ombro com o ombro esquerdo entrando (peito 30->46°) e a bacia 5 cm à frente -> segura -> volta."""
    st = stance()
    ant = stance(hip=V(-0.02, 0, 0.905), chest=(27, 2, 0), hand_l=V(0.20, 0.03, 1.34), elb_l=V(-0.6, 0.4, -0.7),
                 grip_l="fist", wrist_l=(0, -10, 0), hand_r=V(0.13, -0.22, 1.12), stf=D(48))
    hit = stance(hip=V(0.07, 0, 0.895), pel=(32, 6, 0), chest=(46, 10, 0), head=(18, -2, 0),
                 hand_l=V(0.88, 0.0, 1.38), elb_l=V(-0.2, 0.3, -1), ext_l=0.999, grip_l="fist",
                 wrist_l=(0, -10, 0), clav_l=(-12, 0, 0),
                 hand_r=V(0.06, -0.23, 1.14), stf=D(66),
                 foot_r=V(0.27, -0.13, 0.075),
                 foot_l=V(-0.22, 0.14, 0.09), toe_l=V(0.62, 0.40, -0.66))
    push = dict(hit, hand_l=V(0.90, 0.0, 1.38), hip=V(0.075, 0, 0.895))
    ret = _mixp(push, st, 0.55); ret["hand_l"] = V(0.66, 0.01, 1.36); ret["wrist_l"] = (0, -30, 0); ret["ext_l"] = 0.997; ret["grip_l"] = "open"
    ret2 = _mixp(ret, st, 0.6)
    return build("jab", [(1, st, "io"), (3, ant, "io"), (5, hit, "oo"), (7, push, "l"), (9, ret, "io"),
                         (11, ret2, "io"), (13, st, "io")], nframes=14)


@act
def cross():
    """Estocada do Glaive (forte, 11 desenhos): carrega 2 desenhos (bacia recua e baixa, glaive deita na
    horizontal ao lado da cabeça, as duas mãos no bastão); dá um passo longo com o pé da frente, a bacia avança
    25 cm e o braço do glaive estica inteiro na altura do ombro, com o tronco inclinado para dentro do golpe;
    no ativo a mão livre volta ao bastão atrás da direita (estocada de lança com as duas mãos, os dois braços
    separados e à frente do peito). Peito nunca abaixo de 24° (sem mostrar a nuca)."""
    st = stance()
    load1 = stance(hip=V(-0.05, 0, 0.90), pel=(30, 3, 0), chest=(38, 0, 0), head=(16, -4, 0),
                   hand_r=V(0.06, -0.22, 1.20), elb_r=V(-0.7, -0.6, -0.4), stf=D(20), lg=0.30, elb_l=V(-0.4, 0.4, -1))
    load2 = stance(hip=V(-0.08, 0, 0.88), pel=(34, 4, 0), chest=(44, -2, 0), head=(16, -4, 0),
                   hand_r=V(-0.06, -0.22, 1.26), elb_r=V(-0.9, -0.6, -0.1), stf=D(4), lg=0.32, elb_l=V(-0.4, 0.4, -1),
                   foot_r=V(0.22, -0.13, 0.075), knee_r=V(1, -0.2, 0.1), foot_l=V(-0.23, 0.14, 0.075))
    go = stance(hip=V(0.09, 0, 0.87), pel=(24, 8, 0), chest=(30, 12, 0), head=(12, -2, 0),
                hand_r=V(0.40, -0.19, 1.27), elb_r=V(-0.5, -0.6, -0.5), ext_r=0.85, stf=D(2), lg=-0.30,
                elb_l=V(-0.4, 0.4, -0.9),
                foot_r=V(0.38, -0.13, 0.13), toe_r=V(0.9, -0.1, -0.35), knee_r=V(1, -0.1, 0.4),
                foot_l=V(-0.23, 0.14, 0.10), toe_l=V(0.6, 0.3, -0.72))
    hit = stance(hip=V(0.26, 0, 0.835), pel=(22, 14, 0), chest=(26, 20, 0), head=(10, 6, 0),
                 hand_r=V(0.94, -0.16, 1.27), elb_r=V(-0.4, -0.6, -0.6), ext_r=0.999, stf=D(1), lg=-0.32,
                 elb_l=V(-0.3, 0.3, -1),
                 foot_r=V(0.62, -0.13, 0.075), knee_r=V(1, -0.1, 0.15),
                 foot_l=V(-0.23, 0.14, 0.13), toe_l=V(0.58, 0.0, -0.81), knee_l=V(1, 0.0, 0.0), lext_l=0.999)
    hold = dict(hit, hand_r=V(0.96, -0.16, 1.27), hip=V(0.27, 0, 0.83))
    r1 = stance(hip=V(0.18, 0, 0.855), pel=(22, 8, 0), chest=(27, 12, 0), head=(12, 0, 0),
                hand_r=V(0.74, -0.18, 1.25), stf=D(8), lg=-0.30, elb_l=V(-0.4, 0.4, -0.9),
                foot_r=V(0.62, -0.13, 0.075),
                foot_l=V(-0.23, 0.14, 0.11), toe_l=V(0.62, 0.20, -0.74))
    r2 = stance(hip=V(0.11, 0, 0.875), hand_r=V(0.50, -0.20, 1.18), stf=D(22), hand_l=V(0.40, 0.01, 1.28),
                foot_r=V(0.44, -0.13, 0.13), toe_r=V(0.9, -0.1, -0.35), knee_r=V(1, -0.1, 0.4),
                foot_l=V(-0.23, 0.14, 0.09), toe_l=V(0.62, 0.35, -0.70))
    r3 = stance(hip=V(0.03, 0, 0.905), hand_r=V(0.30, -0.22, 1.12), stf=D(34), foot_r=V(0.26, -0.13, 0.08))
    return build("cross", [(1, st, "io"), (3, load1, "io"), (5, load2, "io"), (7, go, "l"), (9, hit, "oo"),
                           (11, hold, "l"), (13, r1, "io"), (15, r2, "io"), (17, r3, "io"), (19, st, "io"),
                           (21, st, "l")])


# ============================================================ chutes
@act
def kick_front():
    """Chute médio (11 desenhos), perna esquerda: o peso passa para o pé da frente (que não sai do lugar), o
    joelho recolhe NA FRENTE do corpo, a perna estica inteira na altura do quadril com o tronco inclinando para
    trás, segura, recolhe o joelho e pousa. Mão livre na frente do peito, glaive em pé (contrapeso)."""
    st = stance()
    sh = stance(hip=V(0.135, 0, 0.895), pel=(28, 2, 0), chest=(32, 0, 0),
                foot_l=V(-0.12, 0.13, 0.22), toe_l=V(0.45, 0.30, -0.84), knee_l=V(1, 0.2, 0.4),
                hand_r=V(0.16, -0.23, 1.11), stf=D(55), hand_l=V(0.28, 0.02, 1.27))
    cham = stance(hip=V(0.16, 0, 0.885), pel=(32, -6, 0), chest=(34, -8, 0), head=(14, 0, 0),
                  foot_l=V(0.22, 0.08, 0.52), knee_l=V(1, 0.0, 0.7), toe_l=V(0.40, 0.05, -0.92),
                  hand_r=V(0.10, -0.24, 1.13), stf=D(72), hand_l=V(0.22, 0.02, 1.24), elb_l=V(-0.5, 0.4, -0.7))
    opn = stance(hip=V(0.17, 0, 0.885), pel=(34, -12, -4), chest=(34, -14, -6), head=(14, 4, 0),
                 foot_l=V(0.62, 0.07, 0.80), knee_l=V(0.6, 0.0, 1), toe_l=V(0.85, 0.0, 0.05), lext_l=0.90,
                 hand_r=V(0.06, -0.25, 1.13), stf=D(80), hand_l=V(0.18, 0.02, 1.22), elb_l=V(-0.5, 0.4, -0.6))
    ext = stance(hip=V(0.17, 0, 0.885), pel=(34, -16, -8), chest=(34, -20, -10), head=(16, 10, 0),
                 foot_l=V(0.94, 0.06, 0.93), knee_l=V(0.3, 0.0, 1), toe_l=V(0.95, 0.0, 0.30), lext_l=0.999,
                 hand_r=V(0.02, -0.26, 1.13), stf=D(86), hand_l=V(0.16, 0.02, 1.20), elb_l=V(-0.5, 0.4, -0.5))
    hold = dict(ext, foot_l=V(0.95, 0.06, 0.935))
    rech = dict(cham, hip=V(0.15, 0, 0.885), foot_l=V(0.20, 0.08, 0.54))
    low = _mixp(cham, st, 0.5); low["foot_l"] = V(-0.06, 0.12, 0.24); low["toe_l"] = V(0.45, 0.30, -0.84); low["hip"] = V(0.13, 0, 0.89)
    land = stance(hip=V(0.05, 0, 0.905), stf=D(45), hand_r=V(0.18, -0.22, 1.10))
    opn2 = dict(opn, foot_l=V(0.58, 0.07, 0.76), lext_l=0.88)
    return build("kick_front", [(1, st, "io"), (3, sh, "io"), (5, cham, "o"), (7, opn, "l"), (9, ext, "oo"),
                                (11, hold, "l"), (13, opn2, "io"), (15, rech, "io"), (17, low, "io"),
                                (19, land, "io"), (21, st, "io")])


@act
def kick_round():
    """Chute alto (forte, 14 desenhos), perna esquerda, achatado no plano da tela (o pé fica a 5-12 cm do meio,
    sem arco em profundidade): agacha um pouco (antecipação), passa o peso para o pé da frente fixo, o joelho
    sobe alto na frente do peito, a perna estica inteira na altura da cabeça com o tronco tombando para trás e a
    glaive subindo para trás como contrapeso; segura 2 desenhos, recolhe o joelho e pousa."""
    st = stance()
    coil = stance(hip=V(-0.02, 0, 0.885), pel=(28, 6, 0), chest=(34, 8, 0), head=(14, -2, 0),
                  hand_r=V(0.16, -0.23, 1.05), stf=D(48), hand_l=V(0.26, 0.02, 1.24), elb_l=V(-0.5, 0.4, -0.8))
    sh = stance(hip=V(0.11, 0, 0.895), pel=(30, 2, 0), chest=(34, 0, 0), head=(14, 0, 0),
                foot_l=V(-0.18, 0.14, 0.14), toe_l=V(0.50, 0.40, -0.77), knee_l=V(1, 0.3, 0.2),
                hand_r=V(0.10, -0.24, 1.10), stf=D(68), hand_l=V(0.24, 0.02, 1.24), elb_l=V(-0.5, 0.4, -0.7))
    cham = stance(hip=V(0.17, 0, 0.885), pel=(36, -8, 0), chest=(36, -10, 0), head=(16, 2, 0),
                  foot_l=V(0.26, 0.10, 0.60), knee_l=V(0.7, 0.0, 0.9), toe_l=V(0.30, 0.05, -0.95),
                  hand_r=V(0.04, -0.26, 1.12), stf=D(90), hand_l=V(0.20, 0.02, 1.26), elb_l=V(-0.5, 0.4, -0.6))
    opn = stance(hip=V(0.18, 0, 0.885), pel=(38, -16, -6), chest=(36, -20, -8), head=(16, 8, 0),
                 foot_l=V(0.66, 0.08, 1.30), knee_l=V(0.2, 0.0, 1), toe_l=V(0.70, 0.0, 0.50), lext_l=0.88,
                 hand_r=V(-0.04, -0.27, 1.12), stf=D(110), hand_l=V(0.18, 0.02, 1.22), elb_l=V(-0.5, 0.4, -0.5))
    ext = stance(hip=V(0.18, 0, 0.885), pel=(40, -24, -10), chest=(36, -30, -12), head=(18, 14, 0),
                 foot_l=V(0.86, 0.06, 1.58), knee_l=V(-0.2, 0.0, 1), toe_l=V(0.60, 0.0, 0.80), lext_l=0.999,
                 hand_r=V(-0.10, -0.28, 1.08), stf=D(128), hand_l=V(0.18, 0.02, 1.18), elb_l=V(-0.5, 0.4, -0.4))
    hold = dict(ext, foot_l=V(0.87, 0.06, 1.57))
    hold2 = dict(ext, foot_l=V(0.72, 0.06, 1.50), pel=(40, -22, -9), chest=(36, -27, -11))
    opnR = dict(opn, foot_l=V(0.64, 0.08, 1.26), stf=D(118), hand_r=V(-0.06, -0.27, 1.10))
    rech = dict(cham, hip=V(0.17, 0, 0.885), foot_l=V(0.32, 0.10, 0.74), knee_l=V(0.7, 0.0, 0.9), stf=D(104),
                hand_r=V(0.00, -0.27, 1.10))
    low = stance(hip=V(0.13, 0, 0.89), pel=(32, -2, 0), chest=(34, -4, 0),
                 foot_l=V(0.06, 0.12, 0.56), knee_l=V(1, 0.1, 0.6), toe_l=V(0.40, 0.2, -0.9),
                 hand_r=V(0.08, -0.25, 1.10), stf=D(85), hand_l=V(0.24, 0.02, 1.26))
    pose = stance(hip=V(0.07, 0, 0.90), foot_l=V(-0.18, 0.14, 0.13), toe_l=V(0.55, 0.45, -0.70),
                  hand_r=V(0.14, -0.23, 1.10), stf=D(62))
    land = stance(hip=V(0.01, 0, 0.91), hand_r=V(0.18, -0.22, 1.09), stf=D(46))
    return build("kick_round", [(1, st, "io"), (3, coil, "io"), (5, sh, "io"), (7, cham, "o"), (9, opn, "l"),
                                (11, ext, "oo"), (13, hold, "l"), (15, opnR, "io"), (17, rech, "io"), (19, low, "io"),
                                (21, pose, "io"), (23, land, "io"), (25, st, "io"), (27, st, "l")], nframes=28)


# ============================================================ reações
@act
def hit_high():
    """dano alto: a cabeça e o tronco vão para trás e ela dobra na cintura para trás, a mão livre sobe para o
    rosto (na frente dele), a glaive se abre sem girar mais que 30°; volta em 3 desenhos."""
    st = stance()
    h1 = stance(hip=V(-0.06, 0, 0.91), pel=(26, -8, 0), chest=(30, -22, 0), head=(16, -34, 0),
                hand_l=V(0.29, 0.01, 1.40), elb_l=V(-0.6, 0.4, -0.5), grip_l="claw", wrist_l=(0, -20, 0),
                hand_r=V(0.10, -0.24, 1.16), stf=D(60))
    h2 = dict(h1, hip=V(-0.09, 0, 0.905), chest=(30, -26, 0), head=(16, -38, 0), hand_l=V(0.20, 0.0, 1.46),
              foot_r=V(0.20, -0.13, 0.075))
    r1 = _mixp(h2, st, 0.45); r2 = _mixp(h2, st, 0.8)
    return build("hit_high", [(1, st, "o"), (3, h1, "oo"), (5, h2, "io"), (7, h2, "io"), (9, r1, "io"),
                              (11, r2, "io"), (13, st, "io")])


@act
def hit_low():
    """dano baixo: dobra para a frente na cintura (golpe na barriga), cabeça desce, as duas mãos vêm à barriga
    na frente do corpo, bacia recua e baixa."""
    st = stance()
    h1 = stance(hip=V(-0.06, 0, 0.88), pel=(26, 16, 0), chest=(30, 34, 0), head=(14, 22, 0),
                hand_l=V(0.30, 0.0, 1.17), elb_l=V(-0.6, 0.4, -0.4), grip_l="claw", wrist_l=(0, -10, 0),
                hand_r=V(0.16, -0.22, 1.00), stf=D(30))
    h2 = dict(h1, hip=V(-0.08, 0, 0.87), chest=(30, 38, 0), head=(14, 26, 0), hand_l=V(0.26, 0.0, 1.08))
    r1 = _mixp(h2, st, 0.45); r2 = _mixp(h2, st, 0.8)
    return build("hit_low", [(1, st, "o"), (3, h1, "oo"), (5, h2, "io"), (7, h2, "io"), (9, r1, "io"),
                             (11, r2, "io"), (13, st, "io")])


@act
def block():
    """defesa: glaive quase vertical na frente do rosto, as duas mãos no bastão (a esquerda acima, cruzando na
    frente do peito), de perfil, queixo baixo. Gira a glaive em 2 desenhos (~20° cada)."""
    st = stance()
    mid = stance(hip=V(-0.04, 0, 0.905), chest=(30, -2, 0), head=(14, 2, 0),
                 hand_r=V(0.24, -0.20, 1.06), stf=D(60), hand_l=V(0.30, -0.02, 1.32))
    b = stance(hip=V(-0.06, 0, 0.90), pel=(26, -2, 0), chest=(30, -4, 0), head=(14, 8, 0),
               hand_r=V(0.26, -0.19, 1.02), stf=D(78), lg=0.40, elb_l=V(-0.3, 0.5, -1), elb_r=V(-0.3, -0.7, -1))
    return build("block", [(1, st, "io"), (3, mid, "io"), (5, b, "oo"), (7, b, "l")])


@act
def knockdown():
    """queda (16 desenhos): o golpe joga cabeça e tronco para trás, os pés saem do chão e ela cai num arco de
    costas (tronco 20 -> 45 -> 75 -> deitada), bate, quica uma vez e fica deitada. A glaive acompanha o corpo
    girando aos poucos (até ~25° por desenho)."""
    hit = stance(hip=V(-0.06, 0, 0.91), pel=(26, -10, 0), chest=(30, -28, 0), head=(16, -40, 0),
                 hand_l=V(0.20, 0.0, 1.50), elb_l=V(-0.6, 0.4, -0.4), grip_l="claw",
                 hand_r=V(0.06, -0.26, 1.24), stf=D(55))
    tip = stance(hip=V(-0.12, 0, 0.86), pel=(24, -24, 0), chest=(28, -40, 0), head=(16, -44, 0),
                 hand_l=V(0.08, 0.0, 1.40), elb_l=V(-0.5, 0.4, -0.5), grip_l="claw",
                 hand_r=V(-0.04, -0.28, 1.20), stf=D(42),
                 foot_r=V(0.22, -0.14, 0.22), knee_r=V(1, -0.1, 0.4), toe_r=V(0.8, -0.1, -0.3),
                 foot_l=V(-0.23, 0.14, 0.075))
    fall1 = dict(hip=V(-0.18, 0, 0.62), pel=(20, -46, 0, 6), chest=(24, -60, 0, 8), head=(14, -40, 0, 8),
                 hand_l=V(-0.20, 0.0, 1.10), elb_l=V(-0.5, 0.4, -0.3), grip_l="claw",
                 hand_r=V(-0.34, -0.30, 0.96), elb_r=V(-0.5, -0.6, -0.3), stf=D(28),
                 foot_l=V(-0.08, 0.14, 0.10), knee_l=V(1, 0.2, 0.5), toe_l=V(0.8, 0.2, -0.3),
                 foot_r=V(0.32, -0.16, 0.36), knee_r=V(0.6, -0.1, 0.8), toe_r=V(0.8, -0.1, 0.2),
                 grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    fall2 = dict(fall1, hip=V(-0.16, 0, 0.36), pel=(10, -72, 0, 12), chest=(12, -78, 0, 14), head=(10, -56, 0, 16),
                 hand_l=V(-0.50, 0.10, 0.70), hand_r=V(-0.56, -0.40, 0.58), stf=D(12, -0.05),
                 foot_l=V(0.30, 0.16, 0.42), knee_l=V(0.3, 0.1, 1), toe_l=V(0.7, 0.2, 0.5),
                 foot_r=V(0.44, -0.20, 0.62), knee_r=V(0.3, -0.1, 1), toe_r=V(0.7, -0.1, 0.6))
    slam = lying_pose(hip=V(-0.10, 0, 0.18), foot_l=V(0.66, 0.16, 0.46), foot_r=V(0.62, -0.22, 0.58),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -62, 0, 30),
                      hand_l=V(-0.56, 0.30, 0.28), hand_r=V(-0.44, -0.50, 0.28), stf=D(4, -0.10))
    bounce = lying_pose(hip=V(-0.10, 0, 0.22), pel=(0, -78, 0, 16), chest=(0, -74, 0, 20), head=(0, -52, 0, 26),
                        foot_l=V(0.78, 0.16, 0.24), foot_r=V(0.72, -0.22, 0.30), stf=D(0, -0.12))
    lie = lying_pose()
    return build("knockdown", [(1, hit, "io"), (3, hit, "io"), (5, tip, "io"), (9, fall1, "i"), (13, fall2, "l"),
                               (15, slam, "o"), (19, bounce, "io"), (23, lie, "io"), (31, lie, "l")])


@act
def getup():
    """levanta (14 desenhos): senta encolhendo os joelhos, vira para um joelho com a glaive cravada à frente
    (apoio), empurra para cima em pé e assenta na guarda. Continua da origem do knockdown."""
    lie = lying_pose()
    sit = dict(hip=V(-0.16, 0, 0.22), pel=(10, -38, 0, 8), chest=(14, -22, 0, 10), head=(14, -6, 0, 6),
               hand_l=V(-0.44, 0.28, 0.12), elb_l=V(-0.6, 0.4, 0.2), grip_l="spread",
               hand_r=V(0.04, -0.30, 0.46), elb_r=V(-0.4, -0.6, -0.2), stf=D(30),
               foot_l=V(0.30, 0.18, 0.08), knee_l=V(0.4, 0.1, 1), toe_l=V(0.85, 0.2, -0.3),
               foot_r=V(0.24, -0.22, 0.08), knee_r=V(0.4, -0.1, 1), toe_r=V(0.85, -0.1, -0.3),
               grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    knee = dict(sit, hip=V(-0.10, 0, 0.44), pel=(22, 14, 0), chest=(28, 22, 0), head=(14, -8, 0),
                hand_r=V(0.22, -0.28, 0.70), stf=D(62), hand_l=V(0.18, 0.02, 0.62), elb_l=V(-0.4, 0.4, -0.5),
                foot_l=V(-0.32, 0.18, 0.08), knee_l=V(0.6, 0.3, -0.6), toe_l=V(0.5, 0.3, -0.8),
                foot_r=V(0.16, -0.20, 0.075), knee_r=V(1, -0.3, 0.6), toe_r=V(0.88, -0.1, -0.47))
    push = crouch_pose(hip=V(-0.06, 0, 0.66), hand_r=V(0.22, -0.26, 0.92), stf=D(70), hand_l=V(0.26, 0.02, 1.02),
                       foot_l=V(-0.26, 0.16, 0.075), foot_r=V(0.20, -0.16, 0.075))
    tall = stance(hip=V(-0.01, 0, 0.93), chest=(30, -2, 0), head=(14, -6, 0), hand_r=V(0.20, -0.22, 1.12), stf=D(62))
    end = stance()
    sitm = _mixp(lie, sit, 0.5); sitm["hip"] = V(-0.14, 0, 0.19)
    kneem = _mixp(sit, knee, 0.5); kneem["hip"] = V(-0.13, 0, 0.32)
    return build("getup", [(1, lie, "io"), (3, lie, "io"), (7, sitm, "io"), (11, sit, "io"), (14, kneem, "io"), (17, knee, "io"),
                           (21, push, "io"), (25, tall, "io"), (27, end, "io")], nframes=28, props={"origem_de": "knockdown"})


@act
def victory():
    """vitória (23 desenhos): ergue a glaive acima da cabeça num arco lento (~20° por desenho), desce e crava o
    pé do bastão no chão ao lado, em pé; a mão livre sobe aberta chamando a neve e a cabeça olha para cima.
    Pose final forte e parada."""
    st = stance()
    a1 = stance(hip=V(0.0, 0, 0.925), hand_r=V(0.18, -0.22, 1.26), stf=D(70), chest=(30, -2, 0))
    a2 = stance(hip=V(0.0, 0, 0.94), pel=(26, 0, 0), chest=(32, -6, 0), head=(14, -10, 0),
                hand_r=V(0.10, -0.20, 1.62), elb_r=V(-0.2, -0.9, 0.3), stf=D(100),
                hand_l=V(0.30, 0.02, 1.26), foot_l=V(-0.20, 0.14, 0.075), foot_r=V(0.19, -0.13, 0.075))
    a3 = dict(a2, hand_r=V(0.04, -0.20, 1.80), stf=D(122), chest=(32, -8, 0), head=(14, -14, 0))
    a4 = dict(a2, hand_r=V(0.02, -0.21, 1.70), stf=D(104))
    a5 = stance(hip=V(0.0, 0, 0.95), pel=(28, 0, 0), chest=(34, -4, 0), head=(14, -8, 0),
                hand_r=V(0.10, -0.24, 1.36), elb_r=V(-0.2, -0.9, -0.4), stf=D(92),
                hand_l=V(0.26, 0.02, 1.30), foot_l=V(-0.18, 0.14, 0.075), foot_r=V(0.18, -0.13, 0.075))
    plant = stance(hip=V(0.0, 0, 0.955), pel=(30, -2, 0), chest=(36, -8, 0), head=(16, -20, 0),
                   hand_r=V(0.14, -0.27, 1.10), elb_r=V(-0.2, -0.9, -0.5), stf=D(90),
                   hand_l=V(0.22, 0.04, 1.80), elb_l=V(0.0, 0.6, -0.5), grip_l="spread", wrist_l=(0, -30, 0),
                   foot_l=V(-0.16, 0.14, 0.075), foot_r=V(0.17, -0.13, 0.075))
    plant2 = dict(plant, hand_l=V(0.20, 0.04, 1.84), head=(16, -24, 0))
    return build("victory", [(1, st, "io"), (5, a1, "io"), (9, a2, "io"), (13, a3, "io"), (17, a4, "io"),
                             (21, a5, "io"), (23, dict(plant, hand_l=V(0.30, 0.03, 1.56), elb_l=V(-0.2, 0.6, -0.7), hand_r=V(0.12, -0.26, 1.22), stf=D(91)), "io"), (25, plant, "oo"), (29, plant, "io"), (35, plant2, "io"), (45, plant2, "l")],
                 nframes=46)


@act
def intro():
    """entrada (18 desenhos): parada com a glaive vertical ao lado e a cabeça baixa; ergue a cabeça, a mão livre
    desenha um arco à frente, a glaive desce em arco lento até a diagonal da guarda (~15° por desenho) e ela
    abre a base. Último desenho = guarda."""
    calm = stance(hip=V(0.0, 0, 0.955), pel=(28, 2, 0), chest=(34, 8, 0), head=(16, 26, 0),
                  hand_r=V(0.16, -0.25, 1.02), elb_r=V(-0.2, -0.9, -0.6), stf=D(90),
                  hand_l=V(0.12, 0.04, 0.94), elb_l=V(-0.2, 0.5, -1), grip_l="open", wrist_l=(0, 0, 0),
                  foot_l=V(-0.10, 0.14, 0.075), foot_r=V(0.10, -0.12, 0.075))
    look = dict(calm, head=(14, -6, 0), chest=(34, -2, 0))
    arc1 = dict(look, hand_l=V(0.40, 0.04, 1.30), elb_l=V(-0.3, 0.5, -0.8), grip_l="spread", wrist_l=(0, -50, 0))
    arc2 = dict(arc1, hand_l=V(0.46, 0.02, 1.52), hand_r=V(0.18, -0.24, 1.06), stf=D(78))
    open_ = stance(hip=V(0.0, 0, 0.93), hand_r=V(0.19, -0.23, 1.08), stf=D(64), hand_l=V(0.38, 0.02, 1.36),
                   foot_l=V(-0.18, 0.14, 0.075), foot_r=V(0.18, -0.13, 0.075))
    arc0 = dict(look, hand_l=V(0.26, 0.04, 1.12), elb_l=V(-0.3, 0.5, -0.9), grip_l="spread", wrist_l=(0, -30, 0))
    return build("intro", [(1, calm, "l"), (7, calm, "io"), (13, look, "io"), (17, arc0, "io"), (21, arc1, "io"), (25, arc2, "io"),
                           (27, open_, "io"), (31, stance(stf=D(42)), "io"), (35, stance(), "io")], nframes=36)


# ============================================================ agachado
@act
def crouch():
    base = crouch_pose()
    def breath(f, P):
        s = osc(f, 16)
        P = dict(P)
        P["hip"] = P["hip"] + V(0, 0, 0.010 * s)
        c = list(P["chest"]); c[1] += 2.0 * s; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0, 0, 0.010 * s); P["hand_r"] = P["hand_r"] + V(0, 0, 0.008 * s)
        return P
    return build("crouch", [(1, base, "l"), (17, base, "l")], loop=True, offset=breath, props={"loop": True})


@act
def crouch_down():
    mid = crouch_pose(hip=V(-0.02, 0, 0.735), pel=(25, 12, 0), chest=(30, 10, 0), head=(13, -9, 0),
                      hand_r=V(0.21, -0.23, 0.97), stf=D(30), hand_l=V(0.32, 0.02, 1.14),
                      foot_l=V(-0.25, 0.15, 0.075), foot_r=V(0.23, -0.14, 0.075))
    return build("crouch_down", [(1, stance(), "io"), (3, mid, "o"), (5, crouch_pose(), "io")])


@act
def crouch_block():
    mid = crouch_pose(hip=V(-0.05, 0, 0.55), hand_r=V(0.24, -0.22, 0.82), stf=D(55), hand_l=V(0.26, -0.04, 1.04))
    blk = crouch_pose(hip=V(-0.07, 0, 0.54), pel=(24, 16, 0), chest=(30, 14, 0), head=(12, 6, 0),
                      hand_r=V(0.26, -0.20, 0.78), stf=D(74), lg=0.36, elb_r=V(-0.3, -0.7, -1),
                      elb_l=V(-0.3, 0.5, -1))
    return build("crouch_block", [(1, crouch_pose(), "io"), (3, mid, "io"), (5, blk, "o")], nframes=6)


@act
def crouch_punch():
    """estocada baixa curta (fraco, 7 desenhos): recua a mão um palmo deitando a glaive, estica o braço inteiro
    na altura do ombro agachado com a lâmina na horizontal, segura e volta."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.05, 0, 0.555), hand_r=V(0.10, -0.23, 0.86), stf=D(16), lg=0.30, elb_l=V(-0.3, 0.4, -1),
                      chest=(32, 20, 0))
    hit = crouch_pose(hip=V(0.05, 0, 0.55), pel=(20, 22, 0), chest=(24, 24, 0), head=(12, -14, 0),
                      hand_r=V(0.60, -0.18, 0.86), elb_r=V(-0.4, -0.6, -0.6), ext_r=0.999, stf=D(0),
                      hand_l=V(0.26, 0.0, 0.96), elb_l=V(-0.3, 0.4, -0.9),
                      foot_r=V(0.30, -0.16, 0.075))
    hold = dict(hit, hand_r=V(0.62, -0.18, 0.86))
    ret = crouch_pose(hip=V(0.0, 0, 0.555), hand_r=V(0.36, -0.22, 0.85), stf=D(18), foot_r=V(0.27, -0.16, 0.075))
    return build("crouch_punch", [(1, c, "io"), (3, ant, "io"), (5, hit, "oo"), (7, hold, "l"), (9, ret, "io"),
                                  (11, _mixp(ret, c, 0.6), "io"), (13, c, "io")])


@act
def crouch_kick():
    """rasteira (10 desenhos): o corpo desce mais, a perna esquerda varre para a frente até ficar longa e
    horizontal rente ao chão, apoiada no pé da frente bem dobrado; a mão livre vai à frente do joelho, a
    glaive sobe para trás (contrapeso, sem girar mais que ~25° por desenho)."""
    c = crouch_pose()
    dip = crouch_pose(hip=V(-0.04, 0, 0.48), pel=(26, 28, 0), chest=(30, 28, 0), head=(12, -18, 0),
                      foot_l=V(-0.22, 0.15, 0.10), knee_l=V(1, 0.3, -0.2), toe_l=V(0.6, 0.4, -0.6),
                      hand_r=V(0.24, -0.25, 0.80), stf=D(32), hand_l=V(0.30, 0.02, 0.86))
    swing = dict(dip, hip=V(-0.01, 0, 0.42), pel=(28, 30, -4), chest=(30, 32, 0),
                 foot_l=V(0.22, 0.12, 0.10), knee_l=V(0.6, 0.2, 1), toe_l=V(0.8, 0.2, -0.3),
                 foot_r=V(0.18, -0.18, 0.075), knee_r=V(1, -0.4, 0.6),
                 hand_r=V(0.30, -0.25, 0.70), stf=D(28), hand_l=V(0.42, 0.02, 0.50), elb_l=V(-0.3, 0.4, -0.6))
    full = dict(swing, hip=V(0.02, 0, 0.38), pel=(28, 36, -6), chest=(30, 46, 0), head=(12, -34, 0),
                foot_l=V(1.00, 0.08, 0.08), knee_l=V(0.0, 0.1, 1), toe_l=V(1, 0.0, 0.12), lext_l=0.999,
                foot_r=V(0.14, -0.18, 0.075), knee_r=V(1, -0.4, 0.7),
                hand_r=V(0.36, -0.25, 0.62), stf=D(24), hand_l=V(0.50, 0.02, 0.36))
    hold = dict(full, foot_l=V(1.01, 0.08, 0.08))
    back = dict(swing, foot_l=V(0.58, 0.11, 0.10), hip=V(0.0, 0, 0.41), stf=D(28))
    tuck = dict(dip, foot_l=V(0.04, 0.13, 0.10), hip=V(0.0, 0, 0.45), stf=D(32))
    return build("crouch_kick", [(1, c, "io"), (3, dip, "io"), (5, swing, "l"), (7, full, "oo"), (9, hold, "l"),
                                 (11, hold, "l"), (13, back, "io"), (15, tuck, "io"), (17, _mixp(tuck, c, 0.6), "io"),
                                 (19, c, "io")])


# ============================================================ no ar
@act
def jump():
    """pulo (14 desenhos): agacha, sobe esticada (pés em ponta, mão livre para cima), encolhe no alto, abre e desce
    com as pernas estendidas para pousar."""
    st = stance()
    sq = stance(hip=V(-0.04, 0, 0.74), pel=(25, 14, 0), chest=(30, 14, 0), head=(12, -4, 0),
                hand_l=V(0.30, 0.02, 1.10), hand_r=V(0.18, -0.24, 0.92), stf=D(34),
                knee_l=V(1, 0.3, 0.3), knee_r=V(1, -0.15, 0.3))
    take = stance(hip=V(0.0, 0, 1.06), pel=(26, 0, 0), chest=(30, -2, 0), head=(14, -8, 0),
                  foot_l=V(-0.12, 0.14, 0.20), toe_l=V(0.3, 0.1, -0.95), foot_r=V(0.08, -0.14, 0.18), toe_r=V(0.35, -0.1, -0.93),
                  hand_l=V(0.30, 0.02, 1.52), grip_l="spread", hand_r=V(0.18, -0.24, 1.28), stf=D(56))
    rise = air_pose(foot_l=V(-0.15, 0.14, 0.40), foot_r=V(0.06, -0.14, 0.36), pel=(24, 8, 0), chest=(30, 10, 0),
                    knee_l=V(1, 0.15, 0.3), knee_r=V(1, -0.1, 0.3), hand_l=V(0.30, 0.02, 1.34))
    top = air_pose()
    fall = air_pose(foot_l=V(-0.12, 0.14, 0.30), foot_r=V(0.08, -0.14, 0.26), pel=(24, 6, 0), chest=(30, 8, 0),
                    head=(12, -6, 0), hand_l=V(0.32, 0.02, 1.28), hand_r=V(0.18, -0.24, 1.14), stf=D(42),
                    knee_l=V(1, 0.1, 0.1), knee_r=V(1, -0.1, 0.1))
    land = stance(hip=V(-0.01, 0, 0.93), foot_l=V(-0.20, 0.14, 0.09), toe_l=V(0.6, 0.15, -0.8),
                  foot_r=V(0.18, -0.14, 0.08), toe_r=V(0.65, -0.1, -0.75), stf=D(40))
    return build("jump", [(1, st, "io"), (3, sq, "io"), (5, take, "o"), (9, rise, "o"), (13, top, "o"), (19, top, "l"),
                          (23, fall, "io"), (27, land, "io")], props={"chao": "livre"})


@act
def jump_kick():
    """chute no ar (8 desenhos): parte do corpo encolhido, recolhe o joelho e estica a perna inteira em diagonal
    para baixo/frente, com a outra perna encolhida e o tronco compacto inclinado para trás; segura."""
    a = air_pose()
    ch = air_pose(pel=(28, 4, 0), chest=(30, 2, 0), head=(12, -8, 0),
                  foot_l=V(0.16, 0.12, 0.60), knee_l=V(1, 0, 0.7), toe_l=V(0.6, 0.1, -0.7),
                  hand_r=V(0.14, -0.25, 1.14), stf=D(58), hand_l=V(0.24, 0.02, 1.22))
    opn = air_pose(pel=(30, -6, 0), chest=(32, -10, 0), head=(12, -6, 0),
                   foot_l=V(0.56, 0.08, 0.50), knee_l=V(0.6, 0, 1), toe_l=V(0.8, 0.0, -0.4), lext_l=0.92,
                   foot_r=V(0.00, -0.14, 0.62), knee_r=V(1, -0.1, 0.6),
                   hand_r=V(0.10, -0.26, 1.16), stf=D(70), hand_l=V(0.22, 0.02, 1.20))
    ext = air_pose(pel=(32, -12, 0), chest=(34, -16, 0), head=(14, -4, 0),
                   foot_l=V(0.84, 0.06, 0.44), knee_l=V(0.4, 0, 1), toe_l=V(0.85, 0.0, -0.40), lext_l=0.999,
                   foot_r=V(-0.02, -0.14, 0.64), knee_r=V(1, -0.1, 0.6),
                   hand_r=V(0.06, -0.27, 1.18), stf=D(80), hand_l=V(0.20, 0.02, 1.18), elb_l=V(-0.4, 0.4, -0.6))
    return build("jump_kick", [(1, a, "io"), (3, ch, "io"), (5, opn, "o"), (7, ext, "oo"), (15, ext, "l")],
                 props={"chao": "livre"})


@act
def jump_punch():
    """estocada no ar (6 desenhos): a glaive vira lança em diagonal para baixo/frente sem girar de uma vez
    (45° -> 20° -> -15° -> -37°): recua a mão, depois o braço estica inteiro ao longo da lâmina."""
    a = air_pose()
    ant = air_pose(chest=(32, 10, 0), hand_r=V(0.06, -0.23, 1.24), elb_r=V(-0.6, -0.6, -0.2), stf=D(18),
                   hand_l=V(0.26, 0.01, 1.22))
    mid = air_pose(pel=(26, 20, 0), chest=(30, 26, 0), head=(14, 0, 0),
                   hand_r=V(0.30, -0.21, 1.12), elb_r=V(-0.5, -0.6, -0.5), ext_r=0.85, stf=D(-16),
                   hand_l=V(0.26, 0.0, 1.20))
    hit = air_pose(pel=(26, 26, 0), chest=(30, 34, 0), head=(14, 6, 0),
                   hand_r=V(0.56, -0.19, 1.02), elb_r=V(-0.4, -0.6, -0.6), ext_r=0.999, stf=D(-36),
                   hand_l=V(0.26, 0.0, 1.16))
    return build("jump_punch", [(1, a, "io"), (3, ant, "io"), (5, mid, "l"), (7, hit, "oo"), (11, hit, "l")],
                 props={"chao": "livre"})


# ============================================================ especial (Joia de Inverno)
SPECIAL_LANCAR = 13          # quadro da action em que o floco sai (desenho 6, igual ao de antes)
@act
def special():
    """JOIA DE INVERNO: gira a glaive num arco por cima da cabeça para trás (~30-40° por desenho), enrola o corpo,
    traz a glaive de volta à frente e solta o floco na altura do peito, com a palma da mão livre empurrando à
    frente (desenho 6). Segura o gesto e volta à guarda. Sem crescer cristais (escala 1)."""
    st = stance()
    s1 = stance(hip=V(-0.02, 0, 0.915), chest=(32, -2, 0), hand_r=V(0.16, -0.22, 1.24), stf=D(70),
                hand_l=V(0.30, 0.02, 1.30))
    s2 = stance(hip=V(-0.05, 0, 0.925), pel=(28, -2, 0), chest=(36, -8, 0), head=(14, -8, 0),
                hand_r=V(0.10, -0.20, 1.44), elb_r=V(-0.3, -0.9, 0.2), stf=D(100),
                hand_l=V(0.24, 0.02, 1.26), elb_l=V(-0.5, 0.4, -0.8))
    s3 = stance(hip=V(-0.08, 0, 0.90), pel=(32, -4, 0), chest=(42, -10, 0), head=(14, -4, 0),
                hand_r=V(-0.04, -0.20, 1.40), elb_r=V(-0.8, -0.6, 0.0), stf=D(125),
                hand_l=V(0.16, 0.02, 1.24), elb_l=V(-0.5, 0.4, -0.7), grip_l="open", wrist_l=(0, -20, 0),
                foot_l=V(-0.23, 0.14, 0.075))
    s4 = stance(hip=V(-0.04, 0, 0.895), pel=(30, 0, 0), chest=(40, -4, 0), head=(14, -4, 0),
                hand_r=V(0.00, -0.22, 1.46), elb_r=V(-0.6, -0.7, 0.2), stf=D(94),
                hand_l=V(0.18, 0.02, 1.26), elb_l=V(-0.5, 0.4, -0.7), grip_l="open")
    s5 = stance(hip=V(0.06, 0, 0.88), pel=(26, 6, 0), chest=(32, 6, 0), head=(14, 0, 0),
                hand_r=V(0.30, -0.22, 1.34), elb_r=V(-0.5, -0.6, -0.4), stf=D(56),
                hand_l=V(0.40, 0.01, 1.32), elb_l=V(-0.3, 0.4, -0.9), grip_l="spread", wrist_l=(0, -60, 0),
                foot_r=V(0.32, -0.13, 0.11), toe_r=V(0.9, -0.1, -0.35), knee_r=V(1, -0.1, 0.4))
    shot = stance(hip=V(0.14, 0, 0.865), pel=(26, 10, 0), chest=(34, 12, 0), head=(14, 2, 0),
                  hand_r=V(0.56, -0.20, 1.30), elb_r=V(-0.4, -0.6, -0.6), ext_r=0.98, stf=D(18),
                  hand_l=V(0.74, 0.0, 1.34), elb_l=V(-0.2, 0.3, -1), ext_l=0.99, grip_l="spread", wrist_l=(0, -80, 0),
                  clav_l=(-10, 0, 0),
                  foot_r=V(0.44, -0.13, 0.075), knee_r=V(1, -0.1, 0.15),
                  foot_l=V(-0.23, 0.14, 0.11), toe_l=V(0.6, 0.2, -0.75))
    hold = dict(shot, hand_l=V(0.76, 0.0, 1.34), hand_r=V(0.57, -0.20, 1.30))
    r1 = stance(hip=V(0.10, 0, 0.88), hand_r=V(0.40, -0.21, 1.20), stf=D(30), hand_l=V(0.50, 0.01, 1.32),
                foot_r=V(0.44, -0.13, 0.075), foot_l=V(-0.23, 0.14, 0.09), toe_l=V(0.62, 0.35, -0.70))
    r2 = stance(hip=V(0.06, 0, 0.90), hand_r=V(0.28, -0.22, 1.12), stf=D(40),
                foot_r=V(0.32, -0.13, 0.12), toe_r=V(0.9, -0.1, -0.35), knee_r=V(1, -0.1, 0.4))
    r3 = stance(hip=V(0.02, 0, 0.91), foot_r=V(0.24, -0.13, 0.08))
    keys = [(1, st, "io"), (3, s1, "io"), (5, s2, "io"), (7, s3, "io"), (9, s4, "io"), (11, s5, "l"),
            (SPECIAL_LANCAR, shot, "oo"), (15, hold, "l"), (21, hold, "l"), (25, r1, "io"), (29, r2, "io"),
            (31, r3, "io"), (33, st, "io"), (35, st, "l")]
    return build("special", keys, props={"evento": {"lancar": (SPECIAL_LANCAR - 1) // 2}})


# ============================================================ medições (antes de renderizar)
CAM_YAW, CAM_PITCH, PPM = 20.0, 6.0, 63.0
_y, _p = math.radians(CAM_YAW), math.radians(CAM_PITCH)
DCAM = Vector((math.cos(_y) * math.cos(_p), math.sin(_y) * math.cos(_p), -math.sin(_p)))
RIGHT = Vector((DCAM.y, -DCAM.x, 0)).normalized(); UP = RIGHT.cross(DCAM).normalized()
MESHES = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.parent == arm]


def mesh_min_z():
    dg = bpy.context.evaluated_depsgraph_get(); m = 1e9
    for o in MESHES:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
        m = min(m, min((M @ v.co).z for v in me.vertices)); oe.to_mesh_clear()
    return m


def scr(p, gz=0.0):
    p = Vector((p.x, p.y, p.z + gz))
    return Vector((p.dot(RIGHT) * PPM, p.dot(UP) * PPM))


PTS = ("hand_l", "hand_r", "foot_l", "foot_r", "pelvis")


def sample_action(name):
    a = bpy.data.actions[name]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    sc = bpy.context.scene; n = int(round(a.frame_range[1]))
    chao = a.get("chao", "livre" if name.startswith("jump") else "pes")
    rows = []
    for f in range(1, n + 1, 2):
        sc.frame_set(f)
        gz = -mesh_min_z() if chao == "pes" else 0.0
        P = arm.pose.bones; r = {}
        for b in PTS:
            pb = P[b]; m = (pb.head + pb.tail) / 2 if b != "pelvis" else pb.head
            r[b] = scr(arm.matrix_world @ m, gz)
        for b in ("upperarm_l", "upperarm_r", "spine_03", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l",
                  "foot_r", "head", "neck_01", "pelvis", "lowerarm_l", "lowerarm_r", "hand_l", "hand_r"):
            r["h_" + b] = scr(arm.matrix_world @ P[b].head, gz)
        M = P["hand_r"].matrix @ arm.data.bones["hand_r"].matrix_local.inverted()
        tip = scr(M @ (G0 + S0 * U_TIP), gz); butt = scr(M @ (G0 + S0 * U_BUTT), gz)
        r["glaive"] = math.degrees(math.atan2(tip.y - butt.y, tip.x - butt.x))
        r["ombros"] = abs(r["h_upperarm_l"].x - r["h_upperarm_r"].x)
        r["prof_mao_l"] = ((P["hand_l"].head - P["spine_03"].head).dot(DCAM)) * 100
        r["prof_crys"] = ((P["crys_sh_l"].head - P["spine_03"].head).dot(DCAM)) * 100
        rows.append(r)
    return rows


def wrapd(a):
    return (a + 180) % 360 - 180


def knee_screen(r, s):
    h, k, f = r["h_thigh_" + s], r["h_calf_" + s], r["h_foot_" + s]
    a = k - h; b = f - k
    return math.degrees(math.atan2(a.x * b.y - a.y * b.x, a.x * b.x + a.y * b.y))


def check(names):
    org = {}
    for n in names:
        a = bpy.data.actions[n]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
        bpy.context.scene.frame_set(1); h = arm.matrix_world @ arm.pose.bones["pelvis"].head
        org[n] = scr(Vector((h.x, h.y, 0)))
    if "knockdown" in org and "getup" in org: org["getup"] = org["knockdown"]
    S = {n: sample_action(n) for n in names}
    ref = {}
    for n, base in (("idle", "idle"), ("crouch", "crouch")):
        if base in S: ref[n] = {b: S[base][0][b] - org[base] for b in PTS}
    FROM_IDLE = {"walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block",
                 "jump", "special", "victory", "crouch_down"}
    TO_IDLE = {"walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "special",
               "intro", "getup"}
    FROM_CR = {"crouch_block", "crouch_punch", "crouch_kick"}
    TO_CR = {"crouch_down", "crouch_punch", "crouch_kick"}
    lines = []
    for n in names:
        rows = S[n]; o = org[n]
        jm = {b: 0.0 for b in PTS}; jq = {b: -1 for b in PTS}
        for i in range(1, len(rows)):
            for b in PTS:
                d = (rows[i][b] - rows[i - 1][b]).length
                if d > jm[b]: jm[b] = d; jq[b] = i
        gl = [abs(wrapd(rows[i]["glaive"] - rows[i - 1]["glaive"])) for i in range(1, len(rows))]
        gq = max(range(len(gl)), key=lambda i: gl[i]) + 1 if gl else 0
        tr = []
        for tag, s_, rset, k in (("ini", FROM_IDLE, "idle", 0), ("fim", TO_IDLE, "idle", -1),
                                 ("ini", FROM_CR, "crouch", 0), ("fim", TO_CR, "crouch", -1)):
            if n in s_ and rset in ref:
                d = max((rows[k][b] - o - ref[rset][b]).length for b in PTS)
                tr.append("%s %.1f" % (tag, d))
        kneel = ""
        if n in ("kick_front", "kick_round", "crouch_kick", "jump_kick"):
            kneel = " joelho_tela max %+.0f" % max(knee_screen(r, "l") for r in rows)
        line = ("%-12s n=%2d pulo(px) " % (n, len(rows)) +
                " ".join("%s=%.0f@%d" % (b.replace("hand_", "m").replace("foot_", "p").replace("pelvis", "bac"), jm[b], jq[b]) for b in PTS) +
                " | glaive max %.0f°@%d | ombros %.0f-%.0f px | mao_l prof max %+.0f cm | crys %+.0f | trans %s%s" % (
                    max(gl) if gl else 0, gq, min(r["ombros"] for r in rows), max(r["ombros"] for r in rows),
                    max(r["prof_mao_l"] for r in rows), max(r["prof_crys"] for r in rows), ",".join(tr) or "-", kneel))
        lines.append(line)
    # comprimento dos ossos (rotação + translação só da bacia; escala deve ser 1)
    worst = 0.0
    for n in names:
        a = bpy.data.actions[n]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
        for f in range(1, int(round(a.frame_range[1])) + 1):
            bpy.context.scene.frame_set(f)
            for pb in arm.pose.bones:
                L0 = pb.bone.length
                if L0 > 1e-4: worst = max(worst, abs(pb.length / L0 - 1))
    lines.append("OSSOS: maior variação de comprimento %.2f%%" % (worst * 100))
    return lines


# ============================================================ roda
if not CHECK_ONLY:
    names = ONLY or list(ACTS)
    for n in names:
        ACTS[n]()
    arm.animation_data.action = None
names_chk = ONLY or list(ACTS)
if "idle" not in names_chk: names_chk = ["idle"] + names_chk
if any(n.startswith("crouch_") for n in names_chk) and "crouch" not in names_chk: names_chk = ["crouch"] + names_chk
out = check(names_chk)
for l in out: print("CHK", l)
open(HERE + "check_ultimo.txt", "w").write("\n".join(out) + "\n")
arm.animation_data.action = None
if not CHECK_ONLY:
    try: bpy.ops.file.make_paths_absolute()
    except Exception as e: print("make_paths_absolute:", e)
    tmp = OUTBL + ".tmp.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, OUTBL)
    print("SALVO", OUTBL)
