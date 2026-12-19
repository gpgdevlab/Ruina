"""Ysolde — 3a passada (18/12): TODAS as 23 ações refeitas do zero por poses-chave (sem camada por cima das antigas).

uso: ~/bvenv/bin/python ysolde_v3.py [-- acao1 acao2 ...]
Abre o blend ORIGINAL (/root/blends6/out/ysolde/anim.blend, só leitura), repesa a saia (placas da cintura seguem
bacia + coxas misturadas), cria as ações e salva /root/anim3/ysolde/anim_v3.blend (caminhos absolutos).

Mesma técnica do ysolde_anim_sf.py: cada pose é uma especificação (bacia, giro de bacia/peito/cabeça, alvos de mão
e tornozelo com polo de cotovelo/joelho) resolvida por IK de 2 ossos, quadro a quadro. Escala 1,0 sempre (sem smear).
Coordenadas: V(frente, x, z); frente = direita da tela; x>0 = lado esquerdo dela (longe da câmera).
Lado perto da câmera = direito. Guarda: pé direito à frente, punho esquerdo à frente.
"""
import sys, os, math
import bpy, bmesh
from mathutils import Vector, Quaternion, Matrix

sys.path.insert(0, "/root/fb")
SRC = "/root/blends6/out/ysolde/anim.blend"
OUT = "/root/anim3/ysolde/anim_v3.blend"
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if ONLY and os.path.exists(OUT):
    bpy.ops.wm.open_mainfile(filepath=OUT)
else:
    bpy.ops.wm.open_mainfile(filepath=SRC)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
arm.animation_data_create()
for pb in arm.pose.bones:
    pb.rotation_mode = "QUATERNION"; pb.scale = (1, 1, 1)
for b in arm.data.bones:
    b.inherit_scale = "FULL"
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
exec(open("/root/anim3/ysolde/_core.py").read())
print("BRACO %.3f+%.3f  PERNA %.3f+%.3f" % (L_UA, L_FA, L_TH, L_CF))


# ============================================================ saia: repeso (bacia + coxas misturadas)
def repesa_saia():
    if arm.get("saia_v3"): return
    ob = bpy.data.objects["Armor"]; me = ob.data
    vg = {g.name: g for g in ob.vertex_groups}
    gi = {g.index: g.name for g in ob.vertex_groups}
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    isl = [-1] * len(bm.verts); k = 0
    for v in bm.verts:
        if isl[v.index] >= 0: continue
        st = [v]; isl[v.index] = k
        while st:
            u = st.pop()
            for e in u.link_edges:
                w = e.other_vert(u)
                if isl[w.index] < 0: isl[w.index] = k; st.append(w)
        k += 1
    info = {}
    for v in me.vertices:
        ws = {gi[g.group]: g.weight for g in v.groups}
        s = info.setdefault(isl[v.index], [9, -9, 0.0, 0.0, 0])
        s[0] = min(s[0], v.co.z); s[1] = max(s[1], v.co.z)
        s[2] += ws.get("thigh_l", 0) + ws.get("thigh_r", 0); s[3] += ws.get("pelvis", 0); s[4] += 1
    saia = {i for i, s in info.items() if s[0] >= 0.74 and s[1] >= 0.95 and s[2] / s[4] > 0.5 and s[3] / s[4] > 0.08}
    zlo = min(info[i][0] for i in saia); zhi = max(info[i][1] for i in saia)
    n = 0
    for v in me.vertices:
        if isl[v.index] not in saia: continue
        t = min(1.0, max(0.0, (v.co.z - zlo) / (zhi - zlo)))
        wp = 0.42 + 0.58 * t * t                  # barra: 42% bacia; cintura: 100% bacia
        sl = min(0.92, max(0.08, 0.5 + v.co.x / 0.16))   # lado: placa da esquerda segue mais a coxa esquerda
        new = {"pelvis": wp, "thigh_l": (1 - wp) * sl, "thigh_r": (1 - wp) * (1 - sl)}
        for g in list(v.groups):
            if gi[g.group] not in new: vg[gi[g.group]].remove([v.index])
        for nm, w in new.items(): vg[nm].add([v.index], w, "REPLACE")
        n += 1
    arm["saia_v3"] = 1
    print("SAIA repesada: %d ilhas, %d vértices, z %.2f-%.2f" % (len(saia), n, zlo, zhi))


repesa_saia()


def build_fn(name, nframes, fn):
    """ação gerada por uma função f -> pose (cada quadro)."""
    if name in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[name])
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data.action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    _prev.clear()
    for f in range(1, nframes + 1):
        key_pose(fn(f), f)
    for fc in _fcurves(act):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    print("ACTION", name, nframes, "quadros")
    return act


def mix(A, B, t):
    return {k: lerp_val(A.get(k, B.get(k)), B.get(k, A.get(k)), t) for k in set(A) | set(B)}


def add(P, **kw):
    """soma deslocamentos: hip=V(..) somam vetores; pel/chest/head somam ângulos."""
    P = dict(P)
    for k, v in kw.items():
        if isinstance(v, Vector) and k in ("hip", "hand_l", "hand_r", "foot_l", "foot_r"): P[k] = P[k] + v
        elif isinstance(v, tuple) and k in ("pel", "chest", "head"):
            a = list(P[k]) + [0] * (4 - len(P[k])); P[k] = tuple(x + y for x, y in zip(a, list(v) + [0] * (4 - len(v))))
        else: P[k] = v
    return P


# ============================================================ poses-base (guarda nova, igual em todas as ações)
HIP_Z = 0.885
def G(**kw):
    """guarda: base 0,47 m (0,5x bacia), pé direito (perto) à frente, punho esquerdo à frente na altura do queixo,
    punho direito colado ao queixo. Corpo de perfil (giro efetivo 0)."""
    P = dict(hip=V(0.0, 0.0, HIP_Z), pel=(10, 8, 0), chest=(14, 15, 0), head=(6, -9, 0),
             hand_l=V(0.36, 0.15, 1.33), elb_l=V(-0.15, 0.25, -1), hand_r=V(0.23, -0.10, 1.27), elb_r=V(-0.2, -0.35, -1),
             foot_l=V(-0.28, 0.16, 0.08), knee_l=V(1, 0.12, 0), toe_l=V(0.85, 0.22, -0.47),
             foot_r=V(0.19, -0.19, 0.08), knee_r=V(1, -0.12, 0), toe_r=V(0.88, -0.08, -0.47),
             grip_l="fist", grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0))
    P.update(kw); return P


def C(**kw):
    """agachada de lutadora: pés escalonados como na guarda, peso no joelho da frente, tronco sobre ele."""
    P = dict(hip=V(-0.03, 0.0, 0.53), pel=(12, 24, 0), chest=(16, 28, 0), head=(6, -8, 0),
             hand_l=V(0.40, 0.15, 1.00), elb_l=V(-0.1, 0.3, -1), hand_r=V(0.28, -0.13, 0.95), elb_r=V(-0.1, -0.45, -1),
             foot_l=V(-0.28, 0.19, 0.08), knee_l=V(1, 0.25, 0.4), toe_l=V(0.85, 0.2, -0.47),
             foot_r=V(0.22, -0.21, 0.08), knee_r=V(1, -0.2, 0.3), toe_r=V(0.88, -0.1, -0.47),
             grip_l="fist", grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0))
    P.update(kw); return P


def AIR(**kw):
    """encolhida no ar (o jogo move o corpo; a bacia fica na altura de pé)."""
    P = dict(hip=V(0.0, 0.0, 1.00), pel=(10, 20, 0), chest=(14, 26, 0), head=(6, -14, 0),
             hand_l=V(0.34, 0.16, 1.28), elb_l=V(-0.2, 0.3, -1), hand_r=V(0.24, -0.12, 1.20), elb_r=V(-0.2, -0.4, -1),
             foot_l=V(-0.20, 0.15, 0.66), knee_l=V(1, 0.08, 0.5), toe_l=V(0.15, 0.1, -1.0),
             foot_r=V(-0.02, -0.16, 0.62), knee_r=V(1, -0.08, 0.5), toe_r=V(0.25, -0.1, -0.97),
             grip_l="fist", grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0))
    P.update(kw); return P


def LIE(**kw):
    """deitada de costas, cabeça para trás (esquerda da tela)."""
    P = dict(hip=V(-0.06, 0.0, 0.17), pel=(0, -86, 0, 18), chest=(0, -88, 0, 22), head=(0, -72, 0, 28),
             hand_l=V(-0.58, 0.40, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.30, -0.46, 0.10), elb_r=V(0, -0.6, -0.4),
             foot_l=V(0.82, 0.16, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.25, 0.9),
             foot_r=V(0.70, -0.22, 0.18), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_l="claw", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0))
    P.update(kw); return P


def shift(P, df):
    P = dict(P)
    for k in ("hip", "hand_l", "hand_r", "foot_l", "foot_r"): P[k] = P[k] + V(df, 0, 0)
    return P


SH_Z = 1.36          # altura do ombro na guarda (medida no primeiro teste); soco reto mira aqui
ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


# ============================================================ parado e andando
@act
def idle():
    """balanço vivo nos joelhos (bacia ~2 cm), 15 desenhos em loop; quadro 0 = guarda exata."""
    def fn(f):
        s = (1 - math.cos(2 * math.pi * (f - 1) / 30)) / 2          # 0 -> 1 -> 0
        return add(G(), hip=V(0.004 * s, 0, -0.022 * s), chest=(0, 2.0 * s, 0), head=(0, -1.5 * s, 0),
                   hand_l=V(0.0, 0, -0.016 * s), hand_r=V(-0.004 * s, 0, -0.014 * s))
    return build_fn("idle", 30, fn)


def walk_pose(phi, S, beta=0.62, lift=0.11, back=False):
    """phi: fase do pé direito (0 = apoio duplo = guarda). S = passada (m por ciclo)."""
    xf = 0.19
    P = G()
    def foot(ph):
        ph %= 1.0
        if ph < beta:
            return xf - S * ph, 0.0, 0.0
        u = (ph - beta) / (1 - beta); e = u * u * (3 - 2 * u)
        return xf - S * beta + S * beta * e, lift * math.sin(math.pi * u), u
    for s, ph in (("r", phi), ("l", phi + 0.5)):
        x, z, u = foot(ph)
        lat = P["foot_" + s].x
        P["foot_" + s] = V(x, lat, 0.08 + z)
        if z > 0:
            pitch = -0.47 - 0.45 * math.sin(math.pi * u) * (1 if not back else -0.6)
            P["toe_" + s] = V(0.85, P["toe_" + s].x, pitch)
            P["knee_" + s] = V(1, P["knee_" + s].x, 0.25)
    bob = (1 - math.cos(4 * math.pi * phi)) / 2
    sw = math.sin(2 * math.pi * phi)
    P = add(P, hip=V(0.0, 0, 0.016 * bob), pel=(4 * sw, 0, 0), chest=(-2 * sw, (-3 if back else 2) * bob, 0),
            hand_l=V(0.0, 0, 0.012 * bob), hand_r=V(0.0, 0, 0.010 * bob))
    if xf - S * beta > -0.35:
        pass
    return P


@act
def walk_fwd():
    # 24 quadros (12 desenhos): 88 px/s x 1,2 -> passada 0,93 m por ciclo; pé de apoio anda para trás na mesma
    # velocidade com que o jogo move o nó, então não patina.
    N = 24; S = 88.0 / 63.0 * (N / 30.0) / 1.2
    return build_fn("walk_fwd", N, lambda f: walk_pose((f - 1) / N, S))


@act
def walk_back():
    N = 30; S = 70.0 / 63.0 * (N / 30.0) / 1.2
    return build_fn("walk_back", N, lambda f: walk_pose(((N - (f - 1)) % N) / N, S, back=True))


# ============================================================ socos
@act
def jab():
    """fraco: 1 guarda, 1 antecipação curta, braço da frente TODO esticado na altura do ombro, segura, volta em 2 tempos."""
    g = G()
    ant = add(g, hip=V(-0.015, 0, -0.01), chest=(-4, 3, 0), hand_l=V(-0.05, 0.0, -0.03), hand_r=V(0.0, 0, 0.01))
    hit = add(g, hip=V(0.07, 0, -0.02), pel=(8, 2, 0), chest=(20, 9, 0), head=(4, -4, 0),
              hand_l=V(1.30, 0.02, SH_Z - 0.03), elb_l=V(-0.1, 0.4, -1), ext_l=0.999, clav_l=(-6, 0, 0),
              hand_r=V(0.16, -0.10, 1.33), foot_r=V(0.23, -0.19, 0.08))
    hit["hand_l"] = V(1.30, 0.02, SH_Z - 0.03); hit["hand_r"] = V(0.18, -0.10, 1.30); hit["foot_r"] = V(0.24, -0.19, 0.08)
    over = add(hit, hip=V(0.012, 0, 0), chest=(2, 1, 0))
    r1 = mix(hit, g, 0.40); r1["ext_l"] = 0.95
    r2 = mix(hit, g, 0.72); r2["ext_l"] = 0.9
    return build("jab", [(1, g, "l"), (3, ant, "io"), (5, hit, "oo"), (7, over, "io"), (9, hit, "io"),
                         (11, r1, "io"), (13, r2, "io"), (15, mix(hit, g, 0.92), "io"), (17, g, "io")])


@act
def cross():
    """forte: carrega o ombro de trás, passo largo do pé da frente, braço de trás TODO esticado (passa à frente do
    corpo, do lado da câmera), ombro e bacia entram, pé de trás gira na ponta; volta em 3 tempos."""
    g = G()
    ant = add(g, hip=V(-0.04, 0, -0.02), pel=(6, 0, 0), chest=(10, 2, 0), head=(2, 2, 0),
              hand_r=V(-0.07, -0.02, -0.01), hand_l=V(-0.06, 0, 0.02), elb_r=V(-0.4, -0.4, -1))
    hit = add(g, hip=V(0.19, 0, -0.06), pel=(-12, 6, 0), chest=(-22, 16, 0), head=(-8, -6, 0),
              hand_r=V(1.45, 0.06, SH_Z - 0.06), elb_r=V(-0.1, -0.5, -1), ext_r=0.999, clav_r=(10, 0, 0),
              hand_l=V(0.30, 0.14, 1.36), elb_l=V(0.2, 0.4, -1),
              foot_r=V(0.33, -0.19, 0.08), foot_l=V(-0.22, 0.16, 0.10), toe_l=V(0.55, 0.22, -0.84))
    hit["hand_r"] = V(1.45, 0.06, SH_Z - 0.08); hit["hand_l"] = V(0.32, 0.14, 1.32)
    hit["foot_r"] = V(0.36, -0.19, 0.08); hit["foot_l"] = V(-0.22, 0.16, 0.10)
    step = mix(ant, hit, 0.35); step["foot_r"] = V(0.27, -0.19, 0.15); step["ext_r"] = 0.8
    step["hand_r"] = V(0.40, -0.07, 1.33)
    pre = mix(ant, hit, 0.72); pre["ext_r"] = 0.93; pre["foot_r"] = V(0.32, -0.19, 0.09)
    over = add(hit, hip=V(0.015, 0, 0), chest=(-2, 2, 0))
    r1 = mix(hit, g, 0.30); r1["ext_r"] = 0.95
    r2 = mix(hit, g, 0.55); r2["foot_r"] = V(0.27, -0.19, 0.12)
    r3 = mix(hit, g, 0.80)
    return build("cross", [(1, g, "l"), (3, ant, "io"), (5, step, "io"), (7, pre, "io"), (9, hit, "oo"),
                           (11, over, "io"), (13, r1, "io"), (15, r2, "io"), (17, r3, "io"),
                           (19, mix(hit, g, 0.93), "io"), (21, mix(hit, g, 0.98), "io"), (23, g, "io")])


# ============================================================ chutes
@act
def kick_front():
    """médio, perna da frente (perto da câmera): bacia vai para o pé de trás, joelho recolhe na frente do corpo,
    perna estica TODA na altura do quadril com o tronco para trás; pé de apoio fixo; bacia volta em rampa."""
    g = G()
    base = dict(hip=V(-0.06, 0, 0.890), pel=(10, -2, 0), chest=(14, -6, 0), head=(6, 2, 0),
                hand_l=V(0.22, 0.15, 1.36), hand_r=V(0.08, -0.12, 1.26), elb_r=V(-0.3, -0.4, -1))
    ch = dict(base, foot_r=V(0.24, -0.17, 0.58), knee_r=V(1, -0.05, 0.8), toe_r=V(0.5, -0.05, -0.85))
    half = dict(base, foot_r=V(0.62, -0.16, 0.72), knee_r=V(0.6, -0.02, 1), toe_r=V(0.8, -0.03, -0.3),
                hip=V(-0.07, 0, 0.885), chest=(14, -20, 0), pel=(10, -10, 0))
    hit = dict(base, foot_r=V(1.30, -0.14, 0.97), knee_r=V(0.2, 0, 1), toe_r=V(0.75, 0.0, 0.25), lext_r=0.999,
               hip=V(-0.08, 0, 0.880), pel=(10, -20, 0), chest=(14, -38, 0), head=(6, 24, 0),
               hand_l=V(0.18, 0.15, 1.32), hand_r=V(-0.02, -0.14, 1.18), elb_l=V(0.1, 0.3, -1))
    over = add(hit, hip=V(0.01, 0, 0))
    rch = dict(ch, foot_r=V(0.32, -0.17, 0.56), hip=V(-0.07, 0, 0.885))
    down = dict(base, foot_r=V(0.22, -0.18, 0.20), toe_r=V(0.85, -0.08, -0.55), hip=V(-0.06, 0, 0.895))
    land = dict(base, foot_r=g["foot_r"], toe_r=g["toe_r"], hip=V(-0.045, 0, 0.900))
    keys = [(1, g, "l"), (3, mix(g, ch, 1.0), "io"), (5, half, "o"), (7, hit, "oo"), (9, over, "io"), (11, hit, "io"),
            (13, rch, "io"), (15, down, "io"), (17, land, "io"),
            (19, mix(land, g, 0.45), "io"), (21, mix(land, g, 0.8), "io"), (23, mix(land, g, 0.96), "io"), (25, g, "io")]
    return build("kick_front", keys)


@act
def kick_round():
    """forte, perna de trás (longe): peso passa ao pé da frente (fixo, joelho dobrado), joelho de trás sobe na frente do
    corpo, perna estica TODA até a altura da cabeça, tronco inclina para trás, braços em contrapeso no plano da tela."""
    g = G()
    sup = V(0.19, -0.19, 0.08)
    sh = add(g, hip=V(0.08, 0, -0.03), pel=(14, 2, 0), chest=(16, 4, 0),
             foot_l=V(0.01, 0, 0.04), toe_l=V(0.5, 0.2, -0.86), hand_r=V(-0.02, 0, -0.02))
    ch = dict(sh, hip=V(0.11, 0, 0.880), pel=(26, -6, 0), chest=(22, -12, 0), head=(4, 10, 0),
              foot_l=V(0.16, 0.10, 0.74), knee_l=V(1, 0.0, 1.0), toe_l=V(0.3, 0.05, -0.95),
              hand_l=V(0.34, 0.20, 1.26), hand_r=V(0.12, -0.18, 1.16), elb_r=V(-0.4, -0.5, -1))
    ext = dict(ch, foot_l=V(0.55, 0.07, 1.05), knee_l=V(0.6, 0.0, 1), toe_l=V(0.8, 0.0, 0.1),
               hip=V(0.11, 0, 0.875), pel=(28, -16, 0), chest=(22, -26, 0), head=(4, 16, 0))
    hit = dict(ch, foot_l=V(1.05, 0.04, 1.72), knee_l=V(0.1, 0.0, 1), toe_l=V(0.8, 0.0, 0.35), lext_l=0.999,
               hip=V(0.10, 0, 0.870), pel=(30, -26, 0), chest=(22, -40, 0), head=(4, 24, 0),
               hand_l=V(0.28, 0.20, 1.16), elb_l=V(0.2, 0.4, -1), hand_r=V(0.04, -0.20, 1.10), elb_r=V(-0.4, -0.5, -1))
    over = add(hit, chest=(0, -2, 0), hip=V(-0.005, 0, 0), foot_l=V(-0.03, 0, 0.0))
    hold = add(hit, foot_l=V(-0.07, 0, -0.04))
    rt = dict(ext, foot_l=V(0.45, 0.08, 0.90), toe_l=V(0.6, 0.05, -0.4))
    rch = dict(ch, foot_l=V(0.10, 0.12, 0.62), hip=V(0.10, 0, 0.880))
    down = dict(sh, foot_l=V(-0.18, 0.16, 0.24), toe_l=V(0.6, 0.2, -0.75), hip=V(0.09, 0, 0.885), pel=(16, 2, 0),
                chest=(16, 2, 0))
    land = dict(sh, foot_l=g["foot_l"], toe_l=g["toe_l"], hip=V(0.07, 0, 0.890))
    keys = [(1, g, "l"), (3, sh, "io"), (5, ch, "io"), (7, ext, "o"), (9, hit, "oo"), (11, over, "io"), (13, hold, "io"),
            (15, rt, "io"), (17, rch, "io"), (19, down, "io"), (21, land, "io"),
            (23, mix(land, g, 0.4), "io"), (25, mix(land, g, 0.72), "io"), (27, mix(land, g, 0.9), "io"),
            (29, mix(land, g, 0.98), "io"), (31, g, "io")]
    for _, P, _e in keys:
        if P is not g and "foot_r" in P: P["foot_r"] = sup
    return build("kick_round", keys)


# ============================================================ reações
@act
def hit_high():
    g = G()
    snap = add(g, hip=V(-0.07, 0, -0.03), pel=(0, -8, 0), chest=(0, -24, 0), head=(0, -30, 0),
               hand_l=V(-0.12, 0.04, 0.10), hand_r=V(-0.14, -0.03, 0.08), elb_l=V(-0.6, 0.4, -0.6), elb_r=V(-0.6, -0.4, -0.6),
               grip_l="claw", grip_r="claw")
    back = add(snap, hip=V(-0.02, 0, -0.01), chest=(0, 4, 0), head=(0, 8, 0))
    return build("hit_high", [(1, g, "l"), (3, snap, "oo"), (5, back, "io"), (7, mix(back, g, 0.45), "io"),
                              (9, mix(back, g, 0.75), "io"), (11, mix(back, g, 0.93), "io"), (13, g, "io")])


@act
def hit_low():
    g = G()
    fold = add(g, hip=V(-0.09, 0, -0.05), pel=(0, 14, 0), chest=(0, 26, 0), head=(0, 16, 0),
               hand_l=V(-0.08, -0.02, -0.18), hand_r=V(-0.05, 0.0, -0.20), elb_l=V(-0.2, 0.6, -0.6), elb_r=V(-0.2, -0.6, -0.6))
    back = add(fold, chest=(0, -6, 0), hip=V(-0.01, 0, 0.01))
    return build("hit_low", [(1, g, "l"), (3, fold, "oo"), (5, back, "io"), (7, mix(back, g, 0.45), "io"),
                             (9, mix(back, g, 0.75), "io"), (11, mix(back, g, 0.93), "io"), (13, g, "io")])


@act
def block():
    g = G()
    b = add(g, hip=V(-0.04, 0, -0.03), chest=(0, 8, 0), head=(0, 10, 0),
            hand_l=V(-0.07, -0.03, 0.14), elb_l=V(0.6, 0.3, -1), hand_r=V(0.04, 0.02, 0.15), elb_r=V(0.6, -0.3, -1))
    return build("block", [(1, g, "l"), (3, mix(g, b, 0.75), "o"), (5, b, "o"), (6, b, "l")])


@act
def knockdown():
    g = G()
    hit = add(g, hip=V(-0.06, 0, -0.01), pel=(0, -12, 0), chest=(0, -30, 0), head=(0, -38, 0),
              hand_l=V(-0.26, 0.08, 0.12), elb_l=V(-0.6, 0.5, -0.4), hand_r=V(-0.24, -0.08, 0.10), elb_r=V(-0.6, -0.5, -0.4),
              grip_l="claw", grip_r="claw")
    arc1 = dict(hit, hip=V(-0.14, 0, 0.84), pel=(4, -26, 0, 4), chest=(6, -46, 0, 6), head=(6, -40, 0, 8),
                foot_r=V(0.30, -0.20, 0.22), knee_r=V(1, -0.1, 0.3), foot_l=V(-0.20, 0.17, 0.08),
                hand_l=V(-0.32, 0.45, 1.25), hand_r=V(-0.38, -0.48, 1.12))
    arc2 = dict(arc1, hip=V(-0.22, 0, 0.60), pel=(6, -40, 0, 8), chest=(8, -52, 0, 12), head=(8, -38, 0, 14),
                foot_r=V(0.36, -0.21, 0.40), toe_r=V(0.6, -0.1, 0.3), foot_l=V(0.10, 0.18, 0.18), knee_l=V(1, 0.1, 0.6),
                hand_l=V(-0.55, 0.45, 0.95), hand_r=V(-0.60, -0.48, 0.80))
    slam = LIE(hip=V(-0.10, 0, 0.19), foot_l=V(0.62, 0.18, 0.55), foot_r=V(0.56, -0.22, 0.66),
               toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -58, 0, 30),
               hand_l=V(-0.58, 0.50, 0.32), hand_r=V(-0.44, -0.55, 0.34))
    bounce = LIE(hip=V(-0.08, 0, 0.22), pel=(0, -78, 0, 16), chest=(0, -74, 0, 20), head=(0, -52, 0, 26),
                 foot_l=V(0.76, 0.16, 0.26), foot_r=V(0.68, -0.22, 0.34))
    lie = LIE()
    return build("knockdown", [(1, g, "l"), (3, hit, "oo"), (5, add(hit, hip=V(-0.04, 0, -0.03)), "io"), (8, arc1, "i"),
                               (11, arc2, "i"), (14, slam, "o"), (18, bounce, "io"), (22, lie, "io"), (31, lie, "l")])


@act
def getup():
    lie = LIE()
    dx = -0.06
    roll = dict(lie, hip=V(-0.14, 0, 0.22), pel=(8, -42, 0, 8), chest=(12, -30, 0, 10), head=(12, -8, 0, 6),
                hand_l=V(-0.44, 0.36, 0.08), elb_l=V(-0.6, 0.4, 0.2), hand_r=V(-0.38, -0.40, 0.08), elb_r=V(-0.6, -0.4, 0.2),
                foot_l=V(0.40, 0.20, 0.08), knee_l=V(0.4, 0.1, 1), toe_l=V(0.85, 0.2, -0.3),
                foot_r=V(0.32, -0.22, 0.08), knee_r=V(0.4, -0.1, 1), toe_r=V(0.85, -0.1, -0.3),
                grip_l="open", grip_r="open")
    kneel = dict(roll, hip=V(dx - 0.02, 0, 0.40), pel=(14, 14, 0), chest=(18, 34, 0), head=(14, -4, 0),
                 foot_l=V(dx - 0.30, 0.19, 0.08), knee_l=V(1, 0.3, -0.2), toe_l=V(0.4, 0.2, -0.9),
                 foot_r=V(dx + 0.24, -0.21, 0.08), knee_r=V(1, -0.2, 0.4), toe_r=V(0.88, -0.1, -0.47),
                 hand_l=V(dx + 0.30, 0.20, 0.62), elb_l=V(-0.1, 0.4, -1), hand_r=V(dx + 0.34, -0.22, 0.56), elb_r=V(-0.1, -0.4, -1),
                 grip_l="fist", grip_r="fist")
    squat = shift(C(hip=V(-0.03, 0, 0.58)), dx)
    rise = shift(G(hip=V(0.0, 0, 0.86), chest=(14, 14, 0)), dx)
    return build("getup", [(1, lie, "l"), (7, roll, "io"), (13, kneel, "io"), (19, squat, "io"),
                           (24, rise, "io"), (29, shift(G(), dx), "io")])


# ============================================================ vitória e entrada
@act
def victory():
    """pose forte: ergue o punho esquerdo (o do Selo) bem alto, mão direita fechada na cintura, peito aberto."""
    g = G()
    tall = G(hip=V(0.0, 0, 0.95), pel=(14, 0, 0), chest=(18, -2, 0), head=(8, -6, 0),
             foot_l=V(-0.20, 0.15, 0.08), foot_r=V(0.14, -0.18, 0.08),
             hand_l=V(0.22, 0.20, 1.10), elb_l=V(-0.2, 0.5, -1), hand_r=V(0.04, -0.26, 0.98), elb_r=V(-0.6, -0.6, -0.2))
    load = dict(tall, hip=V(-0.02, 0, 0.92), chest=(20, 10, 0), head=(8, 10, 0),
                hand_l=V(0.12, 0.14, 1.28), elb_l=V(0.4, 0.4, -1))
    up = dict(tall, hip=V(0.01, 0, 0.955), chest=(22, -8, 0), head=(10, -14, 0), pel=(16, -2, 0),
              hand_l=V(0.16, 0.12, 2.15), elb_l=V(0.3, 0.6, 0.2), ext_l=0.985, grip_l="fist",
              hand_r=V(-0.02, -0.27, 1.00), elb_r=V(-0.7, -0.6, -0.1))
    up2 = add(up, hand_l=V(0.0, 0, 0.03), chest=(0, -1, 0))
    mid = mix(load, up, 0.5); mid["ext_l"] = 0.9
    keys = [(1, g, "l"), (7, tall, "io"), (13, load, "io"), (16, mid, "io"), (19, up, "oo"), (23, up2, "io"), (30, up, "io"),
            (38, up2, "io"), (49, up, "io")]
    return build("victory", keys)


@act
def intro():
    """entrada: em pé, saudação de cavaleira (punho ao peito, cabeça baixa), ergue a cabeça, traça a runa com a mão
    da frente e cai na guarda (último quadro = guarda)."""
    g = G()
    stand = G(hip=V(0.0, 0, 0.96), pel=(12, 0, 0), chest=(16, 2, 0), head=(6, 18, 0),
              foot_l=V(-0.14, 0.14, 0.08), foot_r=V(0.10, -0.17, 0.08),
              hand_l=V(0.18, 0.02, 1.30), elb_l=V(-0.1, 0.6, -1), hand_r=V(0.02, -0.25, 0.86), elb_r=V(-0.6, -0.4, -0.3),
              grip_r="open")
    look = dict(stand, head=(8, -4, 0))
    raise_ = dict(look, hand_l=V(0.40, 0.10, 1.55), elb_l=V(-0.3, 0.5, -1), grip_l="open", wrist_l=(0, -40, 0),
                  chest=(18, -2, 0))
    trace = dict(raise_, hand_l=V(0.52, 0.08, 1.38), wrist_l=(0, -50, 0))
    trace2 = dict(raise_, hand_l=V(0.46, 0.08, 1.24), wrist_l=(0, -50, 0))
    set_ = mix(trace2, g, 0.55); set_["grip_l"] = "fist"
    keys = [(1, stand, "l"), (7, stand, "l"), (11, look, "io"), (15, raise_, "io"), (19, trace, "io"),
            (23, trace2, "io"), (27, set_, "io"), (31, mix(trace2, g, 0.9), "io"), (35, g, "io")]
    return build("intro", keys, nframes=36)


# ============================================================ agachados
@act
def crouch():
    c = C()
    def fn(f):
        s = (1 - math.cos(2 * math.pi * (f - 1) / 16)) / 2
        return add(c, hip=V(0, 0, -0.012 * s), chest=(0, 2.0 * s, 0), hand_l=V(0, 0, -0.012 * s), hand_r=V(0, 0, -0.010 * s))
    return build_fn("crouch", 16, fn)


@act
def crouch_down():
    return build("crouch_down", [(1, G(), "l"), (3, mix(G(), C(), 0.62), "o"), (5, C(), "io")])


@act
def crouch_block():
    c = C()
    b = add(c, hip=V(-0.04, 0, -0.02), chest=(0, -6, 0), head=(0, 12, 0),
            hand_l=V(-0.10, -0.04, 0.20), elb_l=V(0.6, 0.3, -1), hand_r=V(-0.02, 0.02, 0.22), elb_r=V(0.6, -0.3, -1))
    return build("crouch_block", [(1, c, "l"), (3, mix(c, b, 0.75), "o"), (5, b, "o"), (6, b, "l")])


CSH_Z = 1.00
@act
def crouch_punch():
    c = C()
    ant = add(c, hip=V(-0.02, 0, -0.01), chest=(-4, 2, 0), hand_l=V(-0.06, 0, -0.02))
    hit = add(c, hip=V(0.07, 0, 0.0), pel=(8, -2, 0), chest=(20, -6, 0), head=(4, 2, 0),
              hand_l=V(1.20, 0.02, CSH_Z), elb_l=V(-0.1, 0.4, -1), ext_l=0.999, clav_l=(-6, 0, 0),
              hand_r=V(0.20, -0.12, 0.98), foot_r=V(0.27, -0.21, 0.08))
    hit["hand_l"] = V(1.20, 0.02, CSH_Z); hit["foot_r"] = V(0.27, -0.21, 0.08); hit["hand_r"] = V(0.20, -0.12, 0.98)
    over = add(hit, hip=V(0.01, 0, 0))
    r1 = mix(hit, c, 0.45); r1["ext_l"] = 0.95
    return build("crouch_punch", [(1, c, "l"), (3, ant, "io"), (5, hit, "oo"), (7, over, "io"), (9, r1, "io"),
                                  (11, mix(hit, c, 0.82), "io"), (13, c, "io")])


@act
def crouch_kick():
    """rasteira: afunda com o tronco baixo e inclinado à frente, a mão de trás (perto) apoia no chão à frente, e a
    perna da frente (perto da câmera) varre longa e horizontal rente ao chão; a perna de apoio dobra fundo."""
    c = C()
    low = dict(c, hip=V(-0.08, 0, 0.38), pel=(14, 34, 0), chest=(14, 46, 0), head=(6, -30, 0),
               foot_l=V(-0.30, 0.19, 0.08), knee_l=V(1, 0.25, 0.6), toe_l=V(0.6, 0.2, -0.8),
               hand_r=V(0.30, -0.30, 0.09), elb_r=V(-0.6, -0.4, 0.4), grip_r="open",
               hand_l=V(0.30, 0.16, 0.84))
    half = dict(low, hip=V(-0.14, 0, 0.34), foot_r=V(0.62, -0.22, 0.12), knee_r=V(0.4, 0, 1), toe_r=V(0.9, -0.05, -0.2),
                chest=(14, 42, 0))
    hit = dict(low, hip=V(-0.19, 0, 0.32), pel=(10, 22, 0), chest=(12, 30, 0), head=(6, -18, 0),
               foot_r=V(1.35, -0.21, 0.05), knee_r=V(0.1, 0, 1), toe_r=V(1, 0.0, 0.05), lext_r=0.999,
               hand_l=V(0.26, 0.16, 0.80), hand_r=V(0.26, -0.30, 0.09))
    over = add(hit, hip=V(0.01, 0, 0))
    r1 = dict(half, foot_r=V(0.50, -0.22, 0.10))
    low1 = dict(low, hand_r=V(0.26, -0.24, 0.50))
    keys = [(1, c, "l"), (3, low1, "io"), (5, half, "o"), (7, hit, "oo"), (9, over, "io"), (11, hit, "io"),
            (13, r1, "io"), (15, dict(mix(low, c, 0.3), hand_r=V(0.27, -0.26, 0.40)), "io"), (17, mix(low, c, 0.75), "io"), (19, c, "io")]
    return build("crouch_kick", keys)


# ============================================================ pulo e golpes no ar
@act
def jump():
    g = G()
    sq = add(g, hip=V(-0.03, 0, -0.17), pel=(0, 8, 0), chest=(0, 10, 0), head=(0, 4, 0),
             hand_l=V(-0.08, 0, -0.30), hand_r=V(-0.08, 0, -0.30), knee_l=V(1, 0.15, 0.3), knee_r=V(1, -0.15, 0.3))
    take = G(hip=V(0.02, 0, 1.06), pel=(10, -2, 0), chest=(14, -4, 0), head=(6, -6, 0),
             foot_l=V(-0.14, 0.15, 0.10), toe_l=V(0.25, 0.1, -0.97), foot_r=V(0.08, -0.17, 0.12), toe_r=V(0.3, -0.1, -0.95),
             hand_l=V(0.36, 0.16, 1.62), hand_r=V(0.22, -0.16, 1.55))
    rise = AIR(foot_l=V(-0.18, 0.15, 0.40), foot_r=V(0.02, -0.16, 0.36), pel=(10, 10, 0), chest=(14, 14, 0),
               hand_l=V(0.34, 0.16, 1.40), hand_r=V(0.22, -0.14, 1.34))
    top = AIR(foot_l=V(-0.10, 0.15, 0.76), foot_r=V(0.10, -0.16, 0.74), knee_l=V(1, 0.05, 0.8), knee_r=V(1, -0.05, 0.8),
              pel=(10, 30, 0), chest=(14, 34, 0), head=(6, -20, 0), hand_l=V(0.32, 0.16, 1.18), hand_r=V(0.24, -0.12, 1.12))
    fall = AIR(foot_l=V(-0.18, 0.15, 0.36), foot_r=V(0.10, -0.17, 0.32), knee_l=V(1, 0.1, 0.2), knee_r=V(1, -0.1, 0.2),
               pel=(10, 8, 0), chest=(14, 10, 0), head=(6, -6, 0), hand_l=V(0.36, 0.20, 1.34), hand_r=V(0.24, -0.16, 1.26))
    land = add(g, hip=V(-0.02, 0, -0.08), pel=(0, 6, 0), chest=(0, 8, 0), hand_l=V(0, 0, -0.06), hand_r=V(0, 0, -0.06))
    return build("jump", [(1, g, "l"), (3, sq, "io"), (5, take, "o"), (9, rise, "o"), (13, top, "o"), (19, top, "l"),
                          (23, fall, "io"), (25, land, "o"), (27, g, "io")])


@act
def jump_kick():
    """no ar: corpo compacto, perna da frente (perto) estica para baixo e para a frente, a outra recolhe o joelho,
    tronco inclina para trás."""
    a = AIR()
    ch = AIR(foot_r=V(0.18, -0.16, 0.70), knee_r=V(1, -0.02, 0.7), toe_r=V(0.5, -0.05, -0.85),
             pel=(10, 10, 0), chest=(14, 8, 0), foot_l=V(-0.12, 0.15, 0.76), knee_l=V(1, 0.05, 0.8))
    hit = AIR(foot_r=V(1.05, -0.14, 0.30), knee_r=V(0.4, 0, 1), toe_r=V(0.75, 0.0, -0.25), lext_r=0.999,
              foot_l=V(-0.10, 0.15, 0.78), knee_l=V(1, 0.05, 0.9), toe_l=V(0.2, 0.1, -0.98),
              pel=(10, -10, 0), chest=(14, -16, 0), head=(6, 0, 0),
              hand_l=V(0.30, 0.16, 1.34), hand_r=V(0.00, -0.16, 1.26), elb_r=V(-0.4, -0.4, -1))
    half = mix(ch, hit, 0.5); half["lext_r"] = 0.95
    return build("jump_kick", [(1, a, "l"), (3, ch, "io"), (5, half, "o"), (7, hit, "oo"), (15, hit, "l")])


@act
def jump_punch():
    a = AIR()
    ant = add(a, hand_l=V(-0.08, 0, 0.04), chest=(-4, -2, 0))
    hit = AIR(pel=(16, 18, 0), chest=(30, 26, 0), head=(10, 0, 0),
              hand_l=V(1.10, 0.04, 0.82), elb_l=V(-0.1, 0.4, -1), ext_l=0.999, clav_l=(-8, 0, 0),
              hand_r=V(0.18, -0.14, 1.20),
              foot_l=V(-0.18, 0.15, 0.62), foot_r=V(0.06, -0.16, 0.60))
    return build("jump_punch", [(1, a, "l"), (3, ant, "io"), (5, hit, "oo"), (11, hit, "l")])


# ============================================================ especial (Selo do Portão / Grade do Juramento)
SPECIAL_LANCAR_FRAME = 21         # quadro da ação (30 fps): o selo sai da mão da frente (hand_l) -> evento 10
@act
def special():
    """Selo do Portão: abre a mão da frente e traça o selo (círculo grande no plano da tela, na frente do peito, a mão de
    trás fechada no quadril), recolhe a palma até a orelha enrolando o corpo para trás e EMPURRA com a palma aberta da
    mão da frente (hand_l): avanço fundo, tronco inclinado à frente, braço todo esticado na altura do peito, a mão de
    trás puxada para o quadril (contrapeso). Serve também para a Grade."""
    g = G()
    HIPF = V(0.02, -0.21, 1.00)                     # punho de trás no quadril
    open_ = add(g, chest=(4, -2, 0), hand_l=V(0.12, -0.03, -0.04), grip_l="open", wrist_l=(0, -35, 0))
    open_["hand_r"] = HIPF; open_["elb_r"] = V(-0.8, -0.5, -0.3)
    Cc = V(0.48, 0.10, 1.30); R = 0.17
    keys = [(1, g, "l"), (3, mix(g, open_, 0.6), "io"), (5, open_, "io")]
    f = 7
    for k in range(5):                     # círculo: cima -> frente -> baixo -> trás -> cima
        a = math.pi / 2 - k * (2 * math.pi / 4)
        keys.append((f, {"hand_l": Cc + V(R * math.cos(a), 0, R * math.sin(a)), "elb_l": V(-0.2, 0.5, -1),
                         "wrist_l": (0, -45, 0), "grip_l": "open"}, "io"))
        f += 2
    wind = G(hip=V(-0.10, 0, 0.85), pel=(2, 6, 0), chest=(0, 4, 0), head=(2, -2, 0),
             hand_l=V(0.04, 0.10, 1.42), elb_l=V(-0.6, 0.4, -0.7), grip_l="open", wrist_l=(0, -70, 0),
             hand_r=HIPF + V(-0.04, 0, 0), elb_r=V(-0.8, -0.5, -0.3),
             knee_l=V(1, 0.15, 0.2), knee_r=V(1, -0.15, 0.2))
    fire = G(hip=V(0.20, 0, 0.80), pel=(16, 12, 0), chest=(26, 22, 0), head=(10, -14, 0),
             hand_l=V(1.50, 0.02, 1.16), elb_l=V(-0.1, 0.4, -1), ext_l=0.999, grip_l="open", wrist_l=(0, -80, 0),
             clav_l=(-12, 0, 0), hand_r=HIPF + V(0.10, 0, -0.06), elb_r=V(-0.8, -0.5, -0.3),
             foot_r=V(0.44, -0.19, 0.08), foot_l=V(-0.20, 0.16, 0.10), toe_l=V(0.55, 0.22, -0.84))
    pre = mix(wind, fire, 0.45); pre["ext_l"] = 0.85; pre["foot_r"] = V(0.34, -0.19, 0.16)
    over = add(fire, hip=V(0.015, 0, 0), chest=(0, 2, 0))
    rec = dict(fire, hip=V(0.12, 0, 0.84), foot_r=V(0.32, -0.19, 0.10), chest=(22, 16, 0))
    keys += [(17, wind, "io"), (19, pre, "io"), (SPECIAL_LANCAR_FRAME, fire, "oo"), (23, over, "io"), (25, fire, "io"),
             (27, mix(fire, g, 0.30), "io"), (29, mix(rec, g, 0.55), "io"), (31, mix(rec, g, 0.82), "io"),
             (33, mix(rec, g, 0.95), "io"), (35, g, "io")]
    a = build("special", keys)
    a["evento"] = {"lancar": (SPECIAL_LANCAR_FRAME - 1) // 2}
    return a


# ============================================================ roda
names = ONLY or list(ACTS)
for n in names:
    ACTS[n]()
arm.animation_data.action = None
# confere: nenhuma chave de escala
for a in bpy.data.actions:
    for fc in (_fcurves(a) if a.slots else []):
        if fc.data_path.endswith(".scale"): print("AVISO escala em", a.name, fc.data_path)
# medidas da guarda (para calibrar alvos)
arm.animation_data.action = bpy.data.actions["idle"]; arm.animation_data.action_slot = bpy.data.actions["idle"].slots[0]
bpy.context.scene.frame_set(1)
for b in ("upperarm_l", "upperarm_r", "hand_l", "hand_r", "head", "thigh_l", "thigh_r", "pelvis"):
    h = arm.matrix_world @ arm.pose.bones[b].head
    print("GUARDA %-11s frente %.3f  x %.3f  z %.3f" % (b, -h.y, h.x, h.z))
arm.animation_data.action = None
bpy.ops.file.make_paths_absolute()
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=False)
print("SALVO", OUT, sorted(a.name for a in bpy.data.actions))
