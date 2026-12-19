"""Calyx — todas as 23 ações da luta arcade, poses à mão por especificação + IK (base do sistema de poses de
ysolde_anim_sf.py, copiado e adaptado; o jeito de mover é só dela: leve, saltitante, muitos chutes).

uso: /home/ruina/bvenv/bin/python calyx_anim.py [-- acao1 acao2 ...]
Lê out/calyx/geo.blend (ou anim.blend se já existir e houver lista de ações), salva out/calyx/anim.blend.
Coordenadas V(frente, x, z) em "metros de referência" (multiplicados por SCL = proporção da Calyx); frente = -Y do
Blender (direita da tela), x = +X (lado esquerdo dela, longe da câmera). Câmera do lado -X.
yaw>0 abre o peito para a câmera. Golpes de força com braço/perna ESQUERDA (o tronco abre para a câmera).
Ossos extras chaveados: frasco (escala 0 = escondido), brilho (clarão da vitória), aba_c/aba_l/aba_r (abas de trás do
casaco, balanço por mola: inércia do quadril + gravidade + valor "aba" da pose).
"""
import sys, os, math
import bpy
from mathutils import Vector, Quaternion, Matrix

sys.path.insert(0, "/home/ruina/work/scripts")
OUTD = "/home/ruina/work/out/calyx/"
BL = OUTD + "anim.blend"
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src = BL if (ONLY and os.path.exists(BL)) else OUTD + "geo.blend"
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
SCL = H0["pelvis"].z / 1.005          # poses escritas na escala de referência (bacia a 1,005 m)
EXTRA = ("frasco", "brilho", "aba_c", "aba_l", "aba_r")

def V(f, x, z):
    return Vector((x, -f, z)) * SCL


def Qax(ax, deg):
    return Quaternion(Vector(ax), math.radians(deg))


YAW_OFS = {"pel": -10.0, "chest": -14.0, "head": -6.0}   # o idle retargetado é mais fechado que as poses à mão


def ori(a, ofs=0.0):
    """(yaw, pitch, roll, twist) em graus -> quaternion no espaço do armature.
    yaw>0 abre o peito para a câmera (gira para -X); pitch>0 inclina para a frente; roll>0 tomba o topo para +X;
    twist = giro em torno da coluna aplicado antes do pitch (para o corpo deitado)."""
    yaw, pitch, roll, twist = (list(a) + [0, 0, 0, 0])[:4]
    twist += ofs
    return Qax((0, 0, 1), -yaw) @ Qax((1, 0, 0), pitch) @ Qax((0, 1, 0), roll) @ Qax((0, 0, 1), -twist)


def basis_from(d, r):
    d = d.normalized(); r = (r - d * r.dot(d)).normalized(); c = d.cross(r)
    return Matrix((d, r, c)).transposed()


def align(name, d, ref, ref0):
    Q = (basis_from(d, ref) @ basis_from(D0[name], ref0).transposed()).to_quaternion()
    return Q @ R0[name]


def ik2(S, T, L1, L2, pole, ext=0.997):
    v = T - S; dist = v.length
    # trava anatômica (17/12): a junta (cotovelo/joelho) dobra no máximo 150 graus, como num corpo real
    dist = min(max(dist, math.sqrt(L1 * L1 + L2 * L2 - 2 * L1 * L2 * math.cos(math.radians(30))) + 1e-3), (L1 + L2) * ext)
    dv = v.normalized()
    a = (L1 * L1 + dist * dist - L2 * L2) / (2 * dist)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    p = pole - dv * pole.dot(dv)
    if p.length < 1e-6: p = Vector((0, 0, 1)) - dv * dv.z
    p.normalize()
    E = S + dv * a + p * h
    return E, S + dv * dist, p


# eixos de dobra em repouso
N0 = {}
for s in "lr":
    u0 = (H0["lowerarm_" + s] - H0["upperarm_" + s]).normalized(); f0 = (H0["hand_" + s] - H0["lowerarm_" + s]).normalized()
    N0["arm_" + s] = u0.cross(f0).normalized()
    t0 = (H0["calf_" + s] - H0["thigh_" + s]).normalized()
    N0["leg_" + s] = Vector((0, -1, 0)).cross(t0).normalized()

Qr = lambda ax, a: Quaternion(ax, math.radians(a))
GRIP = {"fist": {}, "point": {}, "open": {}, "claw": {}}
for s in "lr":
    for f in ("index", "middle", "ring", "pinky"):
        for k, a in ((1, 75), (2, 95), (3, 60)):
            GRIP["fist"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), a)
            GRIP["point"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), a if f != "index" else 4)
            GRIP["open"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), (6, 4, 2)[k - 1])
            GRIP["claw"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), (25, 35, 20)[k - 1])
    for g, vals in (("fist", (30, 30, 40)), ("point", (30, 30, 40)), ("open", (0, 5, 5)), ("claw", (10, 15, 15))):
        for k, a in enumerate(vals):
            GRIP[g][f"thumb_0{k + 1}_{s}"] = Qr((1, 0, 0), a)


def solve(P):
    """especificação de pose -> (rotações no espaço do armature, posição da bacia)."""
    Rm, Hm, pend = {}, {}, {}
    Qp = ori(P["pel"], YAW_OFS["pel"]); Qc = ori(P["chest"], YAW_OFS["chest"]); Qh = ori(P.get("head", P["chest"]), YAW_OFS["head"])
    for n in ORDER:
        p = PAR[n]
        if p is None:
            Hm[n] = H0[n].copy()
        elif n == "pelvis":
            Hm[n] = P["hip"].copy()
        else:
            Hm[n] = Hm[p] + (Rm[p] @ R0[p].inverted()) @ (H0[n] - H0[p])
        inherit = (Rm[p] @ REL[n]) if p else R0[n]
        if n == "pelvis":
            R = Qp @ R0[n]
        elif n in ("spine_01", "spine_02", "spine_03"):
            w = {"spine_01": 1 / 3, "spine_02": 2 / 3, "spine_03": 1.0}[n]
            R = Qp.slerp(Qc, w) @ R0[n]
        elif n == "neck_01":
            R = Qc.slerp(Qh, 0.5) @ R0[n]
        elif n == "head":
            R = Qh @ R0[n]
        elif n.startswith("clavicle_"):
            s = n[-1]; R = Qc @ ori(P.get("clav_" + s, (0, 0, 0))) @ R0[n]
        elif n.startswith("upperarm_"):
            s = n[-1]
            E, T, _ = ik2(Hm[n], P["hand_" + s], L_UA, L_FA, P["elb_" + s], P.get("ext_" + s, 0.997))
            u = (E - Hm[n]).normalized(); f = (T - E).normalized()
            nn = u.cross(f)
            if nn.length < 1e-4: nn = P["elb_" + s].cross(u)
            nn.normalize(); n0 = N0["arm_" + s]
            R = align(n, u, nn.cross(u), n0.cross(D0[n]))
            pend["lowerarm_" + s] = align("lowerarm_" + s, f, nn.cross(f), n0.cross(D0["lowerarm_" + s]))
        elif n.startswith("thigh_"):
            s = n[-1]
            E, T, pp = ik2(Hm[n], P["foot_" + s], L_TH, L_CF, P["knee_" + s], P.get("lext_" + s, 0.997))
            u = (E - Hm[n]).normalized(); f = (T - E).normalized()
            nn = pp.cross(u).normalized(); n0 = N0["leg_" + s]
            R = align(n, u, nn.cross(u), n0.cross(D0[n]))
            pend["calf_" + s] = align("calf_" + s, f, nn.cross(f), n0.cross(D0["calf_" + s]))
            td = P.get("toe_" + s, V(0.88, 0, -0.47))
            pend["foot_" + s] = align("foot_" + s, td, nn.cross(td), n0.cross(D0["foot_" + s]))
        elif n in pend:
            R = pend[n]
        elif n.startswith("hand_"):
            R = inherit
            w = P.get("wrist_" + n[-1])
            if w: R = ori(w) @ R
        else:
            R = inherit
            g = GRIP[P.get("grip_" + n[-1], "fist")] if n[-1] in "lr" else {}
            if n in g: R = (Rm[p] @ REL[n]) @ g[n]
        Rm[n] = R
    return Rm, Hm


EASE = {"io": lambda t: t * t * (3 - 2 * t), "o": lambda t: 1 - (1 - t) ** 2, "oo": lambda t: 1 - (1 - t) ** 3,
        "i": lambda t: t * t, "l": lambda t: t}


def lerp_val(a, b, t):
    if isinstance(a, Vector): return a.lerp(b, t)
    if isinstance(a, (tuple, list)):
        a = list(a) + [0] * (4 - len(a)); b = list(b) + [0] * (4 - len(b))
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    if isinstance(a, (int, float)): return a + (b - a) * t
    return a if t < 0.5 else b


def expand(keys):
    """keys: lista de (frame, dict, ease). Campos ausentes herdam da chave anterior."""
    out, cur = [], {}
    for f, d, e in keys:
        cur = dict(cur); cur.update(d); out.append((f, cur, e))
    return out


def sample(keys, f):
    if f <= keys[0][0]: return keys[0][1]
    for (fa, A, _), (fb, B, e) in zip(keys, keys[1:]):
        if fa <= f <= fb:
            t = EASE[e]((f - fa) / (fb - fa)) if fb > fa else 1.0
            return {k: lerp_val(A[k], B.get(k, A[k]), t) for k in A}
    return keys[-1][1]




# ============================================================ chaves (com ossos extras)
_prev = {}
XW = Vector((1, 0, 0))


def key_pose(P, frame, aba):
    Rm, Hm = solve(P)
    for n in ORDER:
        p = PAR[n]
        if n in ("aba_c", "aba_l", "aba_r"):
            inh = Rm[p] @ REL[n]
            ax = inh.inverted() @ ((Rm["pelvis"] @ R0["pelvis"].inverted()) @ XW)
            k = {"aba_c": 1.0, "aba_l": 0.85, "aba_r": 0.85}[n]
            basis = Quaternion(ax.normalized(), aba[0] * k)
            Rm[n] = inh @ basis
        else:
            basis = ((Rm[p] @ REL[n]).inverted() @ Rm[n]) if p else (R0[n].inverted() @ Rm[n])
        if n in _prev and basis.dot(_prev[n]) < 0: basis = -basis
        _prev[n] = basis.copy()
        pb = arm.pose.bones[n]; pb.rotation_quaternion = basis
        pb.keyframe_insert("rotation_quaternion", frame=frame, group=n)
    pb = arm.pose.bones["pelvis"]
    pb.location = R0["pelvis"].inverted() @ (P["hip"] - H0["pelvis"])
    pb.keyframe_insert("location", frame=frame, group="pelvis")
    for n, key in (("frasco", "frasco"), ("brilho", "brilho")):
        s = max(1e-3, float(P.get(key, 0.0)))
        pb = arm.pose.bones[n]; pb.scale = (s, s, s); pb.keyframe_insert("scale", frame=frame, group=n)
    return Rm, Hm


def pel_pitch(Rm):
    d = (Rm["pelvis"] @ R0["pelvis"].inverted()) @ Vector((0, 0, 1))
    return math.atan2(-d.y, d.z)        # >0 = tombou para a frente


def build(name, keys, nframes=None, loop=False, offset=None, props=None):
    """keys: (frame, dict, ease). offset(f, P) -> P ajuste procedural. As abas do casaco seguem uma mola."""
    if name in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[name])
    keys = expand(keys)
    last = nframes or keys[-1][0]
    if loop: last = keys[-1][0] - 1
    Ps = []
    for f in range(1, last + 1):
        P = dict(sample(keys, f))
        if offset: P = offset(f, P)
        Ps.append(P)
    # mola das abas: alvo = compensa gravidade (inclinação da bacia) + inércia do quadril + "aba" da pose
    info = []
    for P in Ps:
        Rm, Hm = solve(P); info.append((pel_pitch(Rm), Hm["pelvis"].copy()))
    th, vel = 0.0, 0.0
    seq = list(range(len(Ps))) * (3 if loop else 1)
    out = [0.0] * len(Ps)
    for k, i in enumerate(seq):
        pit, hp = info[i]
        hp0 = info[i - 1][1] if (i > 0 or loop) else hp
        v_f = -(hp.y - hp0.y) if (i > 0 or loop) else 0.0
        v_z = (hp.z - hp0.z) if (i > 0 or loop) else 0.0
        pit_c = max(-0.9, min(0.9, pit))
        tgt = -0.85 * pit_c + 5.0 * v_f - 2.0 * v_z + Ps[i].get("aba", 0.0)
        tgt = max(-0.5, min(1.2, tgt))
        acc = 0.30 * (tgt - th) - 0.32 * vel
        vel += acc; th += vel
        out[i] = th
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data.action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    _prev.clear()
    for f, P in enumerate(Ps, start=1):
        key_pose(P, f, (out[f - 1],))
    for fc in _fcurves(act):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    if props:
        for k, v in props.items(): act[k] = v
    print("ACTION", name, last, "quadros")
    return act


def _fcurves(act):
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    return action_get_channelbag_for_slot(act, act.slots[0]).fcurves


# ============================================================ poses-base (estilo Calyx: baixa, nas pontas dos pés)
def stance(**kw):
    """guarda: perna direita (perto da câmera) à frente, calcanhares erguidos, punho esquerdo alto junto ao queixo,
    mão de vidro baixa e aberta perto da bandoleira (pronta para puxar um frasco). Peito meio aberto para a câmera."""
    P = dict(hip=V(0.0, 0.0, 0.90), pel=(22, 6, 0), chest=(36, 10, -3), head=(18, -4, 0),
             hand_l=V(0.28, 0.12, 1.40), elb_l=V(-0.2, 0.4, -1), hand_r=V(0.34, -0.18, 1.16), elb_r=V(-0.4, -0.6, -1),
             foot_l=V(-0.30, 0.17, 0.10), knee_l=V(1, 0.25, 0), toe_l=V(0.62, 0.2, -0.78),
             foot_r=V(0.21, -0.19, 0.08), knee_r=V(1, -0.3, 0), toe_r=V(0.78, -0.15, -0.62),
             grip_l="fist", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wrist_r=(0, 20, 0),
             frasco=0.0, brilho=0.0, aba=0.0)
    P.update(kw); return P


def crouch_pose(**kw):
    P = dict(hip=V(-0.04, 0.0, 0.50), pel=(22, 22, 0), chest=(34, 30, -2), head=(16, -10, 0),
             hand_l=V(0.38, 0.12, 0.98), elb_l=V(-0.1, 0.4, -1), hand_r=V(0.40, -0.20, 0.80), elb_r=V(-0.2, -0.6, -1),
             foot_l=V(-0.27, 0.22, 0.10), knee_l=V(1, 0.35, 0.5), toe_l=V(0.6, 0.2, -0.8),
             foot_r=V(0.26, -0.22, 0.08), knee_r=V(1, -0.3, 0.3), toe_r=V(0.85, -0.1, -0.5),
             grip_l="fist", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wrist_r=(0, 20, 0),
             frasco=0.0, brilho=0.0, aba=0.0)
    P.update(kw); return P


def air_pose(**kw):
    P = dict(hip=V(0.0, 0.0, 1.00), pel=(20, 18, 0), chest=(30, 24, 0), head=(16, -14, 0),
             hand_l=V(0.34, 0.16, 1.28), elb_l=V(-0.2, 0.3, -1), hand_r=V(0.30, -0.18, 1.14), elb_r=V(-0.3, -0.5, -1),
             foot_l=V(-0.18, 0.16, 0.72), knee_l=V(1, 0.1, 0.6), toe_l=V(0.1, 0.1, -1.0),
             foot_r=V(-0.04, -0.16, 0.66), knee_r=V(1, -0.1, 0.6), toe_r=V(0.2, -0.1, -0.98),
             grip_l="fist", grip_r="claw", wrist_r=(0, 20, 0), frasco=0.0, brilho=0.0, aba=0.0)
    P.update(kw); return P


def lying_pose(**kw):
    P = dict(hip=V(-0.05, 0.0, 0.17), pel=(0, -86, 0, 18), chest=(0, -88, 0, 22), head=(0, -70, 0, 30),
             hand_l=V(-0.55, 0.42, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.30, -0.50, 0.10), elb_r=V(0, -0.6, -0.4),
             foot_l=V(0.82, 0.16, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.25, 0.9),
             foot_r=V(0.72, -0.24, 0.16), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_l="claw", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0), frasco=0.0, brilho=0.0, aba=0.0)
    P.update(kw); return P


def shift(P, df, hip_only=False, hip_f=None):
    P = dict(P)
    if hip_f is not None:
        h = P["hip"] / SCL; P["hip"] = V(hip_f, h.x, h.z)
    for k in (("hip",) if hip_only else ("hip", "hand_l", "hand_r", "foot_l", "foot_r")):
        P[k] = P[k] + V(df, 0, 0)
    return P


def add(P, **kw):
    """soma deslocamentos V a chaves vetoriais (ex.: add(P, hip=V(0,0,-0.03)))."""
    P = dict(P)
    for k, v in kw.items(): P[k] = P[k] + v
    return P


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


# ============================================================ ações
@act
def idle():
    """balanço saltitante: duas quicadas por ciclo nas pontas dos pés, mãos acompanhando com atraso."""
    base = stance()
    N = 20
    def bounce(f, P):
        t = (f - 1) / N
        b = math.sin(2 * math.pi * 2 * t) ** 2            # 0 em cima, 1 embaixo (duas vezes)
        lag = math.sin(2 * math.pi * 2 * (t - 0.06)) ** 2
        P = dict(P)
        P["hip"] = P["hip"] + V(0.0, 0, -0.045 * b)
        c = list(P["chest"]); c[1] += 3.0 * b; c[0] += 2.0 * math.sin(2 * math.pi * t); P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0.0, 0, -0.035 * lag)
        P["hand_r"] = P["hand_r"] + V(0.015 * math.sin(2 * math.pi * t), 0, -0.030 * lag)
        P["toe_l"] = V(0.62 - 0.12 * (1 - b), 0.2, -0.78 - 0.2 * (1 - b))
        P["toe_r"] = V(0.78 - 0.15 * (1 - b), -0.15, -0.62 - 0.25 * (1 - b))
        P["aba"] = 0.06 * math.sin(2 * math.pi * 2 * (t - 0.1))
        return P
    return build("idle", [(1, base, "l"), (N + 1, base, "l")], loop=True, offset=bounce)


def step_cycle(name, sign):
    """passos curtos e quicados (o jogo desloca o corpo): pé que apoia escorrega na direção oposta."""
    base = stance(chest=(36, 14, -3), pel=(22, 8, 0))
    N = 16; S = 0.22
    fl0 = base["foot_l"] / SCL; fr0 = base["foot_r"] / SCL
    def cyc(f, P):
        t = ((f - 1) % N) / N
        P = dict(P)
        for foot, f0, ph in (("foot_r", fr0, 0.0), ("foot_l", fl0, 0.5)):
            u = (t - ph) % 1.0
            if u < 0.5:      # no ar (meia volta), vai para a frente (sign=+1) ou para trás
                w = u / 0.5; e = w * w * (3 - 2 * w)
                df = sign * S * (e - 0.5); dz = 0.085 * math.sin(math.pi * w)
            else:            # apoiado: escorrega de volta
                w = (u - 0.5) / 0.5
                df = sign * S * (0.5 - w); dz = 0.0
            P[foot] = V(f0.y * -1 + df, f0.x, f0.z + dz)
            tk = "toe_" + foot[-1]
            if dz > 0.01: P[tk] = V(0.45, 0.1 if foot[-1] == "l" else -0.1, -0.9)
        hop = abs(math.sin(2 * math.pi * 2 * t))
        P["hip"] = P["hip"] + V(0.012 * sign * math.sin(2 * math.pi * 2 * t), 0, -0.035 + 0.030 * hop)
        P["hand_l"] = P["hand_l"] + V(0, 0, 0.02 * math.sin(2 * math.pi * 2 * t + 1))
        P["hand_r"] = P["hand_r"] + V(0.02 * math.sin(2 * math.pi * t), 0, 0.02 * math.sin(2 * math.pi * 2 * t + 1.5))
        P["aba"] = (0.22 if sign > 0 else -0.10) + 0.08 * math.sin(2 * math.pi * 2 * t)
        return P
    return build(name, [(1, base, "l"), (N + 1, base, "l")], loop=True, offset=cyc)


@act
def walk_fwd():
    return step_cycle("walk_fwd", +1)


@act
def walk_back():
    return step_cycle("walk_back", -1)


def mixp(A, B, t):
    """pose intermediária entre duas especificações completas (t=0 -> A, t=1 -> B)."""
    return {k: lerp_val(A[k], B.get(k, A[k]), t) for k in A}


@act
def jab():
    """jab da mão de vidro (da frente, perto da câmera), rápido e solto: a mão recua um palmo e a bacia afunda,
    o pé da frente desliza, o ombro direito entra (tronco fecha), o braço estica na altura do rosto com o punho
    girando, a luva fica no queixo; volta pelo mesmo caminho."""
    st = stance()
    prep = stance(hip=V(-0.01, 0, 0.89), chest=(40, 11, -3), hand_r=V(0.27, -0.17, 1.30), elb_r=V(-0.5, -0.7, -0.7),
                  grip_r="fist", wrist_r=(0, 6, 0))
    hit = stance(hip=V(0.08, 0, 0.88), pel=(14, 8, 0), chest=(12, 13, -2), head=(14, -2, 0),
                 hand_r=V(1.00, -0.10, 1.43), elb_r=V(-0.2, -1, -0.5), ext_r=0.999, grip_r="fist", wrist_r=(0, 0, -45),
                 clav_r=(12, 0, 0), hand_l=V(0.26, 0.10, 1.41), foot_r=V(0.30, -0.19, 0.08),
                 foot_l=V(-0.27, 0.17, 0.11), toe_l=V(0.52, 0.2, -0.83))
    snap = dict(hit, hand_r=V(1.04, -0.10, 1.42))
    back = mixp(hit, prep, 0.6); back["ext_r"] = 0.997
    mid = mixp(prep, hit, 0.5)
    mid.update(elb_r=V(-0.4, -1, -0.9), ext_r=0.75)     # braço a 75% do comprimento: cotovelo dobrado ~80 graus
    return build("jab", [(1, st, "io"), (3, prep, "io"), (5, mid, "l"), (7, hit, "oo"), (9, snap, "l"),
                         (11, back, "io"), (13, st, "io")])


@act
def cross():
    """direto de esquerda (luva, mão de trás): carrega girando quadril e ombro para trás com a luva na bochecha e o
    calcanhar de trás no chão; explode girando o quadril (peito abre para a câmera), a bacia avança e baixa, o
    calcanhar de trás sobe e pivota na ponta, o joelho de trás entra; a mão de vidro volta ao queixo. Segura e
    recolhe em dois tempos."""
    st = stance()
    load = stance(hip=V(-0.05, 0, 0.89), pel=(12, 6, 0), chest=(20, 8, -3), head=(16, -2, 0),
                  hand_l=V(0.18, 0.17, 1.43), elb_l=V(-0.4, 0.5, -0.8), hand_r=V(0.34, -0.18, 1.24),
                  foot_l=V(-0.30, 0.17, 0.09), toe_l=V(0.85, 0.2, -0.5))
    hit = stance(hip=V(0.14, 0, 0.86), pel=(50, 10, 0), chest=(66, 14, 2), head=(26, -4, 0),
                 hand_l=V(1.10, 0.00, 1.43), elb_l=V(-0.2, 0.6, -1), ext_l=0.999, clav_l=(-14, 0, 0), wrist_l=(0, 0, 40),
                 hand_r=V(0.24, -0.15, 1.38), grip_r="fist", elb_r=V(-0.3, -0.8, -0.8), wrist_r=(0, 0, 0),
                 foot_l=V(-0.24, 0.14, 0.14), toe_l=V(0.32, -0.28, -0.90), knee_l=V(1, -0.35, 0.1),
                 foot_r=V(0.26, -0.19, 0.08), knee_r=V(1, -0.3, 0.2), aba=0.2)
    snap = dict(hit, hand_l=V(1.13, 0.00, 1.42))
    r1 = mixp(hit, load, 0.45); r1["ext_l"] = 0.997
    r2 = mixp(st, r1, 0.35)
    load0 = mixp(st, load, 0.5)
    mid = mixp(load, hit, 0.45)
    mid.update(elb_l=V(-0.3, 0.6, -1), ext_l=0.75)
    return build("cross", [(1, st, "io"), (3, load0, "io"), (5, load, "io"), (7, mid, "l"), (9, hit, "oo"),
                           (11, snap, "l"), (15, r1, "io"), (18, r2, "io"), (21, st, "io")])


@act
def kick_front():
    """chute frontal de empurrão com a perna esquerda (de trás): o peso passa para o pé da frente (bacia sobe e
    avança), o joelho sobe encolhido, a perna estende empurrando o quadril à frente com o tronco tombando para
    trás e os braços equilibrando; segura, recolhe a câmara e só então pousa atrás."""
    st = stance()
    shift_ = stance(hip=V(0.06, 0, 0.92), pel=(26, 4, 0), chest=(38, 8, -3),
                    foot_l=V(-0.26, 0.16, 0.15), toe_l=V(0.40, 0.15, -0.90), knee_l=V(1, 0.2, 0.2))
    ch = stance(hip=V(0.07, 0, 0.94), pel=(26, -4, 0), chest=(36, 2, -3), head=(18, -6, 0),
                foot_l=V(0.12, 0.10, 0.58), knee_l=V(1, 0.05, 0.8), toe_l=V(0.5, 0, -0.85),
                foot_r=V(0.21, -0.19, 0.08), toe_r=V(0.70, -0.40, -0.60), knee_r=V(1, -0.3, 0.1),
                hand_l=V(0.22, 0.22, 1.32), hand_r=V(0.30, -0.22, 1.30), grip_r="fist")
    ext = dict(ch, hip=V(0.11, 0, 0.95), pel=(30, -20, 0), chest=(40, -16, -3), head=(18, 2, 0),
               foot_l=V(1.02, 0.05, 1.14), knee_l=V(0.2, 0, 1), toe_l=V(0.2, 0, 1.0), lext_l=0.999,
               hand_l=V(-0.06, 0.30, 1.12), elb_l=V(-0.3, 0.6, -0.6), hand_r=V(0.30, -0.24, 1.38), aba=0.4)
    hold = dict(ext, foot_l=V(1.05, 0.05, 1.15))
    land = stance(hip=V(0.02, 0, 0.88), foot_l=V(-0.24, 0.16, 0.12), toe_l=V(0.5, 0.2, -0.85), aba=0.1)
    opening = mixp(ch, ext, 0.5)
    opening.update(foot_l=V(0.58, 0.08, 0.92), knee_l=V(0.8, 0.05, 0.9), toe_l=V(0.4, 0, 0.3), lext_l=0.997)
    return build("kick_front", [(1, st, "io"), (3, shift_, "io"), (5, ch, "o"), (7, opening, "l"), (9, ext, "oo"),
                                (12, hold, "l"), (14, opening, "io"), (16, dict(ch, lext_l=0.997), "io"), (19, land, "io"),
                                (21, st, "io")])


@act
def kick_round():
    """chute circular alto (marca dela): encolhe, o joelho esquerdo sobe de lado, o pé de apoio pivota na ponta até o
    calcanhar apontar para o alvo, o quadril vira e o tronco tomba para trás aberto para a câmera; a canela chicoteia
    na altura da cabeça, passa pelo alvo, volta à câmara e pousa. Braço esquerdo vai para trás."""
    st = stance()
    coil = stance(hip=V(-0.02, 0, 0.85), pel=(26, 10, 0), chest=(40, 16, -3), head=(18, -2, 0),
                  foot_l=V(-0.27, 0.17, 0.14), toe_l=V(0.40, 0.15, -0.90), knee_l=V(1, 0.3, 0.2),
                  hand_l=V(0.24, 0.16, 1.34), hand_r=V(0.30, -0.20, 1.24))
    ch = stance(hip=V(0.04, 0, 0.95), pel=(52, -6, 6), chest=(52, -10, 6), head=(24, 2, 0),
                foot_l=V(0.04, 0.30, 0.86), knee_l=V(1, -0.2, 0.5), toe_l=V(0.3, 0.2, -0.9),
                foot_r=V(0.18, -0.18, 0.08), toe_r=V(0.30, -0.75, -0.60), knee_r=V(1, -0.5, 0.1),
                hand_l=V(-0.08, 0.34, 1.12), elb_l=V(-0.3, 0.6, -0.4), hand_r=V(0.30, -0.22, 1.40), grip_r="fist",
                aba=0.2)
    ext = dict(ch, hip=V(0.04, 0, 0.95), pel=(72, -22, 10), chest=(60, -30, 10), head=(28, 10, 0),
               foot_l=V(0.92, -0.02, 1.56), knee_l=V(0.2, -0.9, 0.4), toe_l=V(0.9, 0, 0.4), lext_l=0.999,
               toe_r=V(-0.25, -0.80, -0.50), knee_r=V(0.4, -1, 0.1),
               hand_l=V(-0.30, 0.38, 0.98), hand_r=V(0.24, -0.26, 1.44), aba=0.5)
    thru = dict(ext, foot_l=V(0.84, -0.22, 1.46), pel=(78, -20, 10), chest=(64, -26, 10))
    fol = dict(ext, foot_l=V(0.56, -0.30, 1.16), knee_l=V(1, -0.6, 0.4), lext_l=0.997, pel=(70, -14, 8),
               chest=(60, -20, 8), toe_r=V(-0.10, -0.80, -0.55))
    rech = dict(ch, foot_l=V(0.10, 0.10, 0.84), knee_l=V(1, 0, 0.6), toe_r=V(0.40, -0.65, -0.60))
    land = stance(hip=V(0.00, 0, 0.87), foot_l=V(-0.25, 0.16, 0.12), toe_l=V(0.5, 0.2, -0.85),
                  foot_r=V(0.20, -0.19, 0.08), aba=0.2)
    turn = mixp(ch, ext, 0.35)
    turn.update(foot_l=V(0.30, 0.22, 1.10), knee_l=V(0.6, -0.5, 0.6), toe_l=V(0.5, 0.1, -0.4), lext_l=0.997)
    whip = mixp(ch, ext, 0.7)
    whip.update(foot_l=V(0.66, 0.08, 1.42), knee_l=V(0.3, -0.8, 0.5), toe_l=V(0.8, 0, 0.2))
    ch_sobe = mixp(coil, ch, 0.6)                 # o joelho subindo (meio da câmara)
    return build("kick_round", [(1, st, "io"), (3, coil, "io"), (5, ch_sobe, "o"), (7, turn, "l"), (9, whip, "l"),
                                (11, ext, "oo"), (13, thru, "l"), (15, fol, "io"), (19, rech, "io"), (24, land, "io"),
                                (28, st, "io")])


@act
def hit_high():
    st = stance()
    hit = stance(hip=V(-0.08, 0, 0.88), pel=(18, -6, 0), chest=(30, -22, -6), head=(20, -38, 0),
                 hand_l=V(0.10, 0.26, 1.46), elb_l=V(-0.6, 0.5, -0.4), hand_r=V(0.12, -0.32, 1.30), grip_r="claw",
                 grip_l="claw")
    return build("hit_high", [(1, st, "o"), (3, hit, "oo"), (7, dict(hit, hip=V(-0.06, 0, 0.88)), "io"), (13, st, "io")])


@act
def hit_low():
    st = stance()
    hit = stance(hip=V(-0.10, 0, 0.84), pel=(20, 24, 0), chest=(30, 40, 0), head=(18, 10, 0),
                 hand_l=V(0.12, 0.10, 1.04), elb_l=V(-0.4, 0.6, -0.6), hand_r=V(0.16, -0.18, 1.00), grip_r="claw")
    return build("hit_low", [(1, st, "o"), (3, hit, "oo"), (7, dict(hit, hip=V(-0.08, 0, 0.85)), "io"), (13, st, "io")])


@act
def block():
    """antebraço de vidro erguido na frente do rosto, punho esquerdo protegendo atrás."""
    st = stance()
    blk = stance(hip=V(-0.05, 0, 0.86), pel=(18, 8, 0), chest=(26, 16, -3), head=(14, 10, 0),
                 hand_r=V(0.30, -0.06, 1.56), elb_r=V(0.5, -0.4, -1), grip_r="fist", wrist_r=(0, 0, 0),
                 hand_l=V(0.20, 0.10, 1.30), elb_l=V(0.4, 0.4, -1))
    return build("block", [(1, st, "io"), (3, blk, "o"), (6, blk, "l")])


@act
def crouch():
    base = crouch_pose()
    def breath(f, P):
        s = math.sin(2 * math.pi * (f - 1) / 16)
        P = dict(P)
        P["hip"] = P["hip"] + V(0, 0, 0.012 * s)
        c = list(P["chest"]); c[1] += 2.0 * s; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0, 0, 0.014 * s); P["hand_r"] = P["hand_r"] + V(0, 0, 0.012 * s)
        return P
    return build("crouch", [(1, base, "l"), (17, base, "l")], loop=True, offset=breath)


@act
def crouch_down():
    return build("crouch_down", [(1, stance(), "io"), (3, crouch_pose(hip=V(-0.03, 0, 0.64)), "o"), (5, crouch_pose(), "io")])


@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.08, 0, 0.47), pel=(20, 16, 0), chest=(28, 20, 0), head=(14, 12, 0),
                      hand_r=V(0.28, -0.08, 1.10), elb_r=V(0.6, -0.4, -1), grip_r="fist", wrist_r=(0, 0, 0),
                      hand_l=V(0.22, 0.10, 0.96), elb_l=V(0.6, 0.3, -1))
    return build("crouch_block", [(1, crouch_pose(), "io"), (3, blk, "o"), (6, blk, "l")])


@act
def crouch_punch():
    """soco baixo de esquerda, rápido, com o ombro entrando."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.06, 0, 0.49), chest=(26, 28, -2), hand_l=V(0.22, 0.16, 0.98))
    hit = crouch_pose(hip=V(0.05, 0, 0.51), pel=(36, 22, 0), chest=(54, 22, 2), head=(22, -6, 0),
                      hand_l=V(0.96, 0.02, 0.96), elb_l=V(-0.1, 0.5, -1), ext_l=0.999, clav_l=(-8, 0, 0),
                      hand_r=V(0.22, -0.22, 0.98), grip_r="fist")
    ant = mixp(ant, hit, 0.35); ant["ext_l"] = 0.997
    return build("crouch_punch", [(1, c, "io"), (3, ant, "io"), (5, hit, "oo"), (8, hit, "l"),
                                  (11, crouch_pose(hand_l=V(0.5, 0.15, 0.98)), "io"), (13, c, "io")])


@act
def crouch_kick():
    """rasteira: mão de vidro apoiada no chão, perna esquerda varre rente ao chão bem à frente."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.06, 0, 0.42), pel=(26, 28, 0), chest=(30, 36, 0),
                      hand_r=V(0.26, -0.32, 0.14), elb_r=V(-0.3, -0.6, 0.2), grip_r="open")
    sweep = dict(hip=V(0.02, 0.0, 0.34), pel=(40, 30, -4), chest=(40, 38, 0), head=(20, -18, 0),
                 foot_r=V(0.02, -0.24, 0.08), knee_r=V(1, -0.5, 0.6), toe_r=V(0.88, -0.1, -0.47),
                 hand_r=V(0.30, -0.36, 0.06), elb_r=V(-0.6, -0.5, 0.3), grip_r="open",
                 hand_l=V(0.20, 0.16, 0.78), elb_l=V(-0.2, 0.4, -1), knee_l=V(0, 0.2, 1))
    mid = dict(sweep, foot_l=V(0.55, 0.32, 0.12), toe_l=V(0.6, 0.6, -0.1), knee_l=V(0.3, 0.6, 1), hip=V(0.0, 0, 0.36))
    full = dict(sweep, foot_l=V(1.06, 0.08, 0.09), toe_l=V(1, 0.05, 0.08), lext_l=0.999, aba=0.3)
    early = dict(sweep, foot_l=V(0.14, 0.30, 0.12), toe_l=V(0.5, 0.6, -0.4), knee_l=V(0.6, 0.6, 1), hip=V(0.01, 0, 0.38))
    return build("crouch_kick", [(1, c, "io"), (3, ant, "io"), (5, early, "l"), (7, mid, "l"), (9, full, "oo"), (12, full, "l"),
                                 (15, dict(mid, foot_l=V(0.45, 0.25, 0.10)), "io"), (19, c, "io")])


@act
def jump():
    st = stance()
    sq = stance(hip=V(-0.05, 0, 0.72), pel=(20, 14, 0), chest=(30, 16, 0), head=(16, 2, 0),
                hand_l=V(0.18, 0.22, 1.00), hand_r=V(0.08, -0.26, 0.92))
    take = stance(hip=V(0.0, 0, 1.04), pel=(20, 0, 0), chest=(30, 2, 0), head=(14, -8, 0),
                  foot_l=V(-0.14, 0.14, 0.13), toe_l=V(0.3, 0.1, -0.95), foot_r=V(0.06, -0.16, 0.13), toe_r=V(0.35, -0.1, -0.94),
                  hand_l=V(0.26, 0.18, 1.56), hand_r=V(0.16, -0.22, 1.50), aba=-0.3)
    rise = air_pose(foot_l=V(-0.16, 0.15, 0.46), foot_r=V(0.04, -0.16, 0.42), pel=(20, 12, 0), chest=(30, 16, 0), aba=-0.2)
    top = air_pose(aba=0.1)
    fall = air_pose(foot_l=V(-0.12, 0.15, 0.34), foot_r=V(0.06, -0.16, 0.30), pel=(20, 8, 0), chest=(30, 12, 0), head=(16, -6, 0),
                    hand_l=V(0.36, 0.30, 1.30), hand_r=V(0.28, -0.32, 1.22), knee_l=V(1, 0.1, 0.1), knee_r=V(1, -0.1, 0.1), aba=0.5)
    land = air_pose(hip=V(0.0, 0, 0.98), pel=(20, 4, 0), chest=(30, 8, 0), head=(16, -4, 0),
                    foot_l=V(-0.22, 0.16, 0.10), toe_l=V(0.6, 0.15, -0.8), foot_r=V(0.14, -0.18, 0.09), toe_r=V(0.65, -0.1, -0.75),
                    knee_l=V(1, 0.15, 0), knee_r=V(1, -0.2, 0), hand_l=V(0.34, 0.26, 1.32), hand_r=V(0.30, -0.24, 1.18), aba=0.5)
    return build("jump", [(1, st, "io"), (3, sq, "io"), (5, take, "o"), (9, rise, "o"), (13, top, "o"), (19, top, "l"),
                          (23, fall, "io"), (27, land, "io")], props={"chao": "livre"})


@act
def jump_kick():
    """voadora: perna esquerda estendida em diagonal para baixo, direita encolhida, braços abertos para equilíbrio."""
    a = air_pose()
    ch = air_pose(pel=(26, 4, 0), chest=(30, 0, 0), head=(16, -8, 0),
                  foot_l=V(0.12, 0.12, 0.64), knee_l=V(1, 0, 0.6), toe_l=V(0.6, 0.1, -0.7),
                  hand_l=V(0.08, 0.30, 1.30), hand_r=V(0.30, -0.18, 1.26))
    ext = air_pose(pel=(40, -14, 0), chest=(42, -20, 0), head=(20, -2, 0),
                   foot_l=V(0.84, 0.04, 0.40), knee_l=V(0.4, 0, 1), toe_l=V(0.85, 0.0, -0.5), lext_l=0.999,
                   foot_r=V(0.00, -0.16, 0.60), knee_r=V(1, -0.1, 0.5),
                   hand_l=V(-0.20, 0.36, 1.22), elb_l=V(0, 0.4, -1), hand_r=V(0.20, -0.30, 1.40), grip_r="fist", aba=0.6)
    return build("jump_kick", [(1, a, "io"), (3, ch, "io"), (5, dict(ext, foot_l=V(0.5, 0.1, 0.48)), "o"),
                               (7, ext, "oo"), (15, ext, "l")], props={"chao": "livre"})


@act
def jump_punch():
    a = air_pose()
    ant = air_pose(chest=(24, 18, 0), hand_l=V(0.12, 0.24, 1.38))
    hit = air_pose(pel=(30, 20, 0), chest=(50, 30, 0), head=(20, 2, 0),
                   hand_l=V(0.82, 0.04, 0.98), elb_l=V(-0.1, 0.5, -1), ext_l=0.999, clav_l=(-8, 0, 0),
                   hand_r=V(0.14, -0.20, 1.20), grip_r="fist", aba=0.3)
    ant = mixp(ant, hit, 0.4); ant["ext_l"] = 0.997
    return build("jump_punch", [(1, a, "io"), (3, ant, "io"), (5, hit, "oo"), (11, hit, "l")], props={"chao": "livre"})


SPECIAL_LANCAR_FRAME = 21          # frame (30 fps) em que o frasco deixa a mão
@act
def special():
    """FRASCO VOLÁTIL: a mão de vidro puxa um frasco da bandoleira, chacoalha três vezes, leva o braço para trás da
    cabeça e arremessa num arco por cima (o frasco some da mão no quadro 'lancar')."""
    st = stance()
    grab = stance(hand_r=V(0.14, -0.04, 1.22), elb_r=V(-0.4, -0.8, -0.5), grip_r="claw", wrist_r=(0, 0, 0),
                  chest=(30, 14, -2), head=(16, 8, 0))
    pull = stance(hand_r=V(0.36, -0.18, 1.32), elb_r=V(-0.3, -0.8, -0.6), grip_r="fist", wrist_r=(0, -10, 0),
                  frasco=1.6, head=(18, 6, 0))
    sh_up = dict(pull, hand_r=V(0.38, -0.18, 1.40)); sh_dn = dict(pull, hand_r=V(0.36, -0.18, 1.28))
    wind = stance(hip=V(-0.08, 0, 0.88), pel=(36, -2, 0), chest=(58, -10, -6), head=(22, -6, 0),
                  hand_r=V(-0.26, -0.26, 1.62), elb_r=V(-0.6, -0.5, 0.6), grip_r="fist", wrist_r=(0, 30, 0),
                  hand_l=V(0.40, 0.08, 1.46), elb_l=V(-0.3, 0.5, -0.8), grip_l="open", frasco=1.6,
                  foot_r=V(0.24, -0.19, 0.08))
    rel = stance(hip=V(0.12, 0, 0.86), pel=(14, 12, 0), chest=(8, 22, 0), head=(14, -6, 0),
                 hand_r=V(0.74, -0.12, 1.66), elb_r=V(-0.4, -1, -0.2), ext_r=0.999, grip_r="open", wrist_r=(0, -30, 0),
                 hand_l=V(-0.05, 0.22, 1.20), elb_l=V(-0.5, 0.5, -0.4), grip_l="fist", frasco=1.6,
                 foot_r=V(0.30, -0.19, 0.08), foot_l=V(-0.24, 0.17, 0.10), toe_l=V(0.45, 0.0, -0.89), aba=0.35)
    fol = dict(rel, hip=V(0.14, 0, 0.84), chest=(4, 30, 0), hand_r=V(0.70, -0.10, 1.10), elb_r=V(-0.3, -1, -0.5),
               frasco=0.0)
    keys = [(1, st, "io"), (4, grab, "io"), (7, pull, "o"), (9, sh_up, "io"), (10, sh_dn, "io"), (11, sh_up, "io"),
            (12, sh_dn, "io"), (13, sh_up, "io"), (17, wind, "io"), (SPECIAL_LANCAR_FRAME, rel, "oo"),
            (SPECIAL_LANCAR_FRAME + 1, dict(rel, frasco=0.0), "l"), (25, fol, "o"), (31, stance(hand_r=V(0.40, -0.18, 1.20)), "io"),
            (35, st, "io")]
    return build("special", keys, props={"evento": {"lancar": (SPECIAL_LANCAR_FRAME - 1) // 2}})


@act
def knockdown():
    st = stance()
    hit = stance(hip=V(-0.06, 0, 0.90), pel=(20, -12, 0), chest=(26, -30, 0), head=(14, -40, 0),
                 hand_l=V(0.10, 0.40, 1.50), elb_l=V(-0.6, 0.5, -0.4), hand_r=V(0.0, -0.45, 1.40), elb_r=V(-0.6, -0.5, -0.4),
                 grip_l="claw", grip_r="claw", aba=-0.3)
    stag = stance(hip=V(-0.12, 0, 0.72), pel=(18, -18, 0), chest=(24, -36, 0), head=(14, -30, 0),
                  hand_l=V(-0.15, 0.50, 1.28), elb_l=V(-0.4, 0.5, -0.6), hand_r=V(-0.10, -0.55, 1.20), elb_r=V(-0.4, -0.5, -0.6),
                  foot_r=V(0.26, -0.20, 0.08), foot_l=V(-0.22, 0.18, 0.08), grip_l="claw", grip_r="claw", aba=-0.4)
    sit = dict(hip=V(-0.10, 0, 0.24), pel=(10, -30, 0, 8), chest=(12, -50, 0, 10), head=(10, -20, 0, 10),
               hand_l=V(-0.50, 0.40, 0.50), elb_l=V(-0.2, 0.5, -0.4), hand_r=V(-0.45, -0.45, 0.45), elb_r=V(-0.2, -0.5, -0.4),
               foot_l=V(0.36, 0.20, 0.10), knee_l=V(0.3, 0.1, 1), toe_l=V(0.7, 0.2, 0.2),
               foot_r=V(0.42, -0.22, 0.16), knee_r=V(0.3, -0.1, 1), toe_r=V(0.75, -0.1, 0.2), aba=0.0)
    slam = lying_pose(hip=V(-0.07, 0, 0.18), foot_l=V(0.68, 0.18, 0.50), foot_r=V(0.62, -0.22, 0.62),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -60, 0, 30),
                      hand_l=V(-0.55, 0.50, 0.30), hand_r=V(-0.40, -0.55, 0.32))
    bounce = lying_pose(hip=V(-0.05, 0, 0.21), pel=(0, -78, 0, 16), chest=(0, -74, 0, 20), head=(0, -50, 0, 26),
                        foot_l=V(0.78, 0.16, 0.22), foot_r=V(0.72, -0.22, 0.30))
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    return build("knockdown", [(1, hit, "io"), (4, dict(hit, hip=V(-0.10, 0, 0.86)), "io"), (8, stag, "i"),
                               (12, sit, "i"), (15, slam, "o"), (19, bounce, "io"), (23, lie, "io"), (31, lie, "l")])


@act
def getup():
    """levanta com um impulso de pernas (kip-up curto): rola para trás sobre os ombros e salta de pé."""
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    roll = lying_pose(hip=V(-0.12, 0, 0.20), pel=(0, -120, 0, 14), chest=(0, -100, 0, 18), head=(0, -70, 0, 24),
                      foot_l=V(0.10, 0.16, 0.95), foot_r=V(0.02, -0.22, 0.88), knee_l=V(0, 0, 1), knee_r=V(0, 0, 1),
                      toe_l=V(-0.3, 0.1, 0.95), toe_r=V(-0.3, -0.1, 0.95),
                      hand_l=V(-0.30, 0.30, 0.08), hand_r=V(-0.28, -0.32, 0.08), elb_l=V(1, 0.5, 0.3), elb_r=V(1, -0.5, 0.3),
                      grip_l="open", grip_r="open")
    kick = dict(roll, hip=V(-0.08, 0, 0.34), pel=(14, 10, 0, 0), chest=(20, 34, 0, 0), head=(16, 0, 0, 0),
                foot_l=V(0.06, 0.18, 0.10), foot_r=V(0.02, -0.22, 0.09), knee_l=V(1, 0.3, 0.6), knee_r=V(1, -0.3, 0.6),
                toe_l=V(0.6, 0.1, -0.8), toe_r=V(0.6, -0.1, -0.8), hand_l=V(0.30, 0.30, 0.60), hand_r=V(0.36, -0.30, 0.50),
                elb_l=V(-0.6, 0.5, -0.4), elb_r=V(-0.6, -0.5, -0.4), aba=0.3)
    squat = crouch_pose(hip=V(-0.04, 0, 0.56), foot_l=V(-0.22, 0.20, 0.10), foot_r=V(0.16, -0.22, 0.08))
    dx = -0.06
    roll, kick, squat = shift(roll, 0.0, hip_only=True, hip_f=-0.12), shift(kick, dx), shift(squat, dx)
    return build("getup", [(1, lie, "io"), (6, roll, "io"), (11, roll, "l"), (15, kick, "o"), (19, squat, "io"),
                           (24, shift(stance(hip=V(0.0, 0, 0.94)), dx), "io"), (28, shift(stance(), dx), "io")])


@act
def victory():
    """ergue um frasco com a mão de vidro e ele se acende forte (clarão âmbar pulsando)."""
    st = stance()
    tall = stance(hip=V(0.0, 0, 0.95), pel=(30, 0, 0), chest=(44, -2, 0), head=(20, -4, 0),
                  foot_l=V(-0.20, 0.17, 0.08), toe_l=V(0.85, 0.2, -0.5), foot_r=V(0.14, -0.18, 0.08), toe_r=V(0.9, -0.15, -0.4),
                  knee_l=V(1, 0.2, 0), knee_r=V(1, -0.2, 0),
                  hand_l=V(0.02, 0.24, 1.02), elb_l=V(0.3, 1, -0.2), grip_l="fist")
    pull = dict(tall, hand_r=V(0.14, -0.04, 1.22), elb_r=V(-0.4, -0.8, -0.5), grip_r="claw", wrist_r=(0, 0, 0))
    got = dict(tall, hand_r=V(0.26, -0.20, 1.36), grip_r="fist", frasco=1.6, head=(20, 8, 0))
    up = dict(tall, hand_r=V(0.16, -0.20, 2.06), elb_r=V(0.2, -1, 0.2), ext_r=0.999, grip_r="fist", wrist_r=(0, 0, 0),
              frasco=1.8, brilho=0.4, head=(22, -30, 0), chest=(46, -8, 2), clav_r=(0, 0, 14))
    keys = [(1, st, "io"), (6, tall, "io"), (11, pull, "io"), (15, got, "o"), (21, up, "oo")]
    f = 23
    for k in range(9):
        keys.append((f, dict(up, brilho=1.25 if k % 2 == 0 else 0.95), "io")); f += 3
    return build("victory", keys)


@act
def intro():
    """ajusta os óculos com a mão esquerda e arrolha o frasco que segura na mão de vidro, depois entra em guarda."""
    rel = stance(hip=V(0.0, 0, 0.95), pel=(30, 0, 0), chest=(44, -2, 0), head=(20, 4, 0),
                 foot_l=V(-0.18, 0.17, 0.08), toe_l=V(0.85, 0.2, -0.5), foot_r=V(0.12, -0.18, 0.08), toe_r=V(0.9, -0.15, -0.4),
                 knee_l=V(1, 0.2, 0), knee_r=V(1, -0.2, 0), hand_l=V(0.02, 0.22, 0.98), elb_l=V(0.2, 1, -0.2), grip_l="open",
                 hand_r=V(0.24, -0.20, 1.14), elb_r=V(-0.2, -1, -0.6), grip_r="fist", wrist_r=(0, 0, 0), frasco=1.6)
    gog = dict(rel, hand_l=V(0.16, 0.06, 1.60), elb_l=V(-0.2, 0.8, -0.4), grip_l="point", head=(20, 0, 0))
    gog2 = dict(gog, hand_l=V(0.15, 0.06, 1.64), head=(20, -6, 0))
    cork = dict(rel, hand_r=V(0.30, -0.10, 1.26), hand_l=V(0.32, -0.06, 1.36), elb_l=V(-0.4, 0.6, -0.6), grip_l="fist",
                head=(20, 14, 0))
    cork2 = dict(cork, hand_l=V(0.32, -0.08, 1.33))
    stow = dict(rel, hand_r=V(0.14, -0.04, 1.22), elb_r=V(-0.4, -0.8, -0.5), grip_r="claw", hand_l=V(0.20, 0.16, 1.30),
                frasco=1.6, head=(18, 6, 0))
    return build("intro", [(1, rel, "io"), (5, gog, "io"), (8, gog2, "io"), (11, gog, "io"), (15, cork, "io"),
                           (18, cork2, "io"), (21, cork, "io"), (25, stow, "io"), (26, dict(stow, frasco=0.0), "l"),
                           (32, stance(), "io")])


@act
def _retrato():
    """pose só para o retrato (o render de sprites ignora ações com '_'): frasco aceso na mão de vidro à altura do queixo."""
    P = stance(hand_r=V(0.30, -0.08, 1.50), elb_r=V(-0.3, -0.7, -1), grip_r="fist", wrist_r=(0, -20, 0), frasco=1.6,
               hand_l=V(0.22, 0.20, 1.16), head=(24, 4, 0), chest=(40, 8, -2))
    return build("_retrato", [(1, P, "l"), (3, P, "l")])


names = ONLY or list(ACTS)
made = {n: ACTS[n]() for n in names}
arm.animation_data.action = None


def report(name, bone):
    a = bpy.data.actions[name]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    sc = bpy.context.scene; n = int(a.frame_range[1]); best = (-9, 0, 0)
    sc.frame_set(1); p0 = arm.pose.bones["pelvis"].head.copy()
    for f in range(1, n + 1, 2):
        sc.frame_set(f); pb = arm.pose.bones[bone]; m = (pb.head + pb.tail) / 2
        fw = -(m.y - p0.y)
        if fw > best[0]: best = (fw, (f - 1) // 2, m.z)
    print("ALCANCE %s %s: %.2f m no quadro %d (altura %.2f)" % (name, bone, best[0], best[1], best[2]))


for n, b in (("jab", "hand_r"), ("cross", "hand_l"), ("kick_front", "foot_l"), ("kick_round", "foot_l"),
             ("crouch_punch", "hand_l"), ("crouch_kick", "foot_l"), ("jump_kick", "foot_l"), ("jump_punch", "hand_l"),
             ("special", "hand_r")):
    if n in made: report(n, b)
arm.animation_data.action = None
tmp = BL + ".tmp.blend"
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
os.replace(tmp, BL)
print("SALVO", BL, len(bpy.data.actions), "acoes")
