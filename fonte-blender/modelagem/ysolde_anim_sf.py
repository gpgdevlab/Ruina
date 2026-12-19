"""Ysolde — animações da luta arcade (rodada pixel/SF) + correções de knockdown/victory.

uso: /home/ruina/bvenv/bin/python ysolde_anim_sf.py [-- acao1 acao2 ...]
Abre out/ysolde/anim.blend, faz backup em anim_pre_sf.blend (só se ainda não existir), cria/substitui apenas as
actions desta rodada e salva anim.blend de volta (escrita atômica: arquivo temporário + os.replace).

Poses feitas à mão por "especificação": posição da bacia, orientação de bacia/peito/cabeça e alvos de IK para
mãos (punho) e tornozelos, com vetores de polo para cotovelo/joelho. As chaves são interpoladas por parâmetro
(com easing por trecho) e o IK é resolvido quadro a quadro, então mãos e pés seguem arcos limpos e os pés de
apoio não escorregam. Coordenadas do personagem: V(frente, x, z) — frente = -Y do Blender (direita da tela),
x = +X do Blender (lado esquerdo dela, longe da câmera), z = altura. A câmera fica do lado -X (lado direito dela).
Regra para não mostrar as costas: golpes com o braço/perna ESQUERDA (longe da câmera), assim o tronco abre
para a câmera no impacto; "aberto" (yaw > 0) = peito virado para a câmera.
"""
import sys, os, math, shutil
import bpy
from mathutils import Vector, Quaternion, Matrix

sys.path.insert(0, "/home/ruina/work/scripts")
BL = "/home/ruina/work/out/ysolde/anim.blend"
BK = "/home/ruina/work/out/ysolde/anim_pre_sf.blend"
D = "/home/ruina/src/una-dinosauria_cmu-mocap/data/"
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

if not os.path.exists(BK):
    shutil.copy2(BL, BK); print("backup:", BK)
bpy.ops.wm.open_mainfile(filepath=BL)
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


def V(f, x, z):
    return Vector((x, -f, z))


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


_prev = {}
def key_pose(P, frame):
    Rm, Hm = solve(P)
    for n in ORDER:
        p = PAR[n]
        basis = ((Rm[p] @ REL[n]).inverted() @ Rm[n]) if p else (R0[n].inverted() @ Rm[n])
        if n in _prev and basis.dot(_prev[n]) < 0: basis = -basis
        _prev[n] = basis.copy()
        pb = arm.pose.bones[n]; pb.rotation_quaternion = basis
        pb.keyframe_insert("rotation_quaternion", frame=frame, group=n)
    pb = arm.pose.bones["pelvis"]
    pb.location = R0["pelvis"].inverted() @ (P["hip"] - H0["pelvis"])
    pb.keyframe_insert("location", frame=frame, group="pelvis")
    return Hm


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


def build(name, keys, nframes=None, loop=False, offset=None):
    """offset(f, P) -> P permite um ajuste procedural por quadro (respiração etc.)."""
    if name in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[name])
    keys = expand(keys)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data.action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    _prev.clear()
    last = nframes or keys[-1][0]
    if loop: last = keys[-1][0] - 1
    hips = []
    for f in range(1, last + 1):
        P = dict(sample(keys, f))
        if offset: P = offset(f, P)
        hips.append(key_pose(P, f))
    if not act.slots:
        pass
    for fc in _fcurves(act):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    print("ACTION", name, last, "quadros")
    return act


def _fcurves(act):
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    return action_get_channelbag_for_slot(act, act.slots[0]).fcurves


# ============================================================ poses-base
F_ = Vector  # alias curto
def stance(**kw):
    """guarda em pé (parecida com o 'idle' retargetado: pé direito/perto à frente, mãos altas)."""
    P = dict(hip=V(0.0, 0.0, 0.93), pel=(10, 4, 0), chest=(14, 8, 0), head=(6, -2, 0),
             hand_l=V(0.36, 0.16, 1.36), elb_l=V(-0.2, 0.3, -1), hand_r=V(0.30, -0.12, 1.28), elb_r=V(-0.2, -0.4, -1),
             foot_l=V(-0.26, 0.17, 0.08), knee_l=V(1, 0.15, 0), toe_l=V(0.85, 0.25, -0.47),
             foot_r=V(0.16, -0.20, 0.08), knee_r=V(1, -0.2, 0), toe_r=V(0.88, -0.1, -0.47),
             grip_l="fist", grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0))
    P.update(kw); return P


def crouch_pose(**kw):
    P = dict(hip=V(-0.04, 0.0, 0.50), pel=(12, 22, 0), chest=(16, 30, 0), head=(6, -6, 0),
             hand_l=V(0.40, 0.14, 0.98), elb_l=V(-0.1, 0.3, -1), hand_r=V(0.32, -0.16, 0.90), elb_r=V(-0.1, -0.5, -1),
             foot_l=V(-0.25, 0.20, 0.08), knee_l=V(1, 0.3, 0.5), toe_l=V(0.85, 0.2, -0.47),
             foot_r=V(0.26, -0.22, 0.08), knee_r=V(1, -0.25, 0.3), toe_r=V(0.88, -0.1, -0.47),
             grip_l="fist", grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0))
    P.update(kw); return P


def air_pose(**kw):
    """encolhida no ar (bacia na altura de pé; o jogo move o corpo)."""
    P = dict(hip=V(0.0, 0.0, 1.00), pel=(10, 18, 0), chest=(14, 24, 0), head=(6, -14, 0),
             hand_l=V(0.36, 0.16, 1.26), elb_l=V(-0.2, 0.3, -1), hand_r=V(0.30, -0.14, 1.16), elb_r=V(-0.2, -0.4, -1),
             foot_l=V(-0.16, 0.16, 0.73), knee_l=V(1, 0.1, 0.6), toe_l=V(0.1, 0.1, -1.0),
             foot_r=V(-0.06, -0.16, 0.69), knee_r=V(1, -0.1, 0.6), toe_r=V(0.2, -0.1, -0.98),
             grip_l="fist", grip_r="fist")
    P.update(kw); return P


def lying_pose(**kw):
    """deitada de costas, cabeça para trás (esquerda da tela), peito um pouco virado para a câmera."""
    P = dict(hip=V(-0.05, 0.0, 0.17), pel=(0, -86, 0, 18), chest=(0, -88, 0, 22), head=(0, -70, 0, 30),
             hand_l=V(-0.55, 0.42, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.35, -0.48, 0.10), elb_r=V(0, -0.6, -0.4),
             foot_l=V(0.85, 0.16, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.25, 0.9),
             foot_r=V(0.78, -0.22, 0.14), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_l="claw", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0))
    P.update(kw); return P


def shift(P, df, hip_only=False, hip_f=None):
    """desloca a pose para a frente (df, m): bacia, mãos e pés."""
    P = dict(P)
    if hip_f is not None:
        P["hip"] = V(hip_f, P["hip"].x, P["hip"].z)
    for k in (("hip",) if hip_only else ("hip", "hand_l", "hand_r", "foot_l", "foot_r")):
        P[k] = P[k] + V(df, 0, 0)
    return P


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


# ============================================================ ações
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
    return build("crouch_down", [(1, stance(), "io"), (3, crouch_pose(hip=V(-0.03, 0, 0.62)), "o"),
                                 (5, crouch_pose(), "io")])


@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.08, 0, 0.47), pel=(12, 16, 0), chest=(18, 20, 0), head=(8, 12, 0),
                      hand_l=V(0.26, 0.10, 1.10), elb_l=V(0.6, 0.2, -1), hand_r=V(0.22, -0.08, 0.98), elb_r=V(0.7, -0.4, -1))
    return build("crouch_block", [(1, crouch_pose(), "io"), (3, blk, "o"), (6, blk, "l")])


def _mixp(A, B, t):
    """mistura duas poses (17/12, rodada "corpo normal": quadro de passagem antes do impacto)."""
    return {k: lerp_val(A.get(k, B.get(k)), B.get(k, A.get(k)), t) for k in set(A) | set(B)}


@act
def crouch_punch():
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.06, 0, 0.49), pel=(8, 22, 0), chest=(8, 28, 0), hand_l=V(0.22, 0.18, 0.98))
    hit = crouch_pose(hip=V(0.04, 0, 0.51), pel=(22, 22, 0), chest=(32, 22, 0), head=(10, -4, 0),
                      hand_l=V(0.95, 0.02, 0.98), elb_l=V(-0.1, 0.4, -1), ext_l=0.999,
                      hand_r=V(0.20, -0.18, 0.92), clav_l=(-8, 0, 0))
    ant = _mixp(ant, hit, 0.3); ant["ext_l"] = 0.8
    return build("crouch_punch", [(1, c, "io"), (3, ant, "io"), (5, hit, "oo"), (8, hit, "l"),
                                  (11, crouch_pose(hand_l=V(0.5, 0.15, 0.98)), "io"), (13, c, "io")])


@act
def crouch_kick():
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.06, 0, 0.42), pel=(12, 28, 0), chest=(14, 36, 0),
                      foot_l=V(-0.22, 0.14, 0.10), knee_l=V(1, 0.3, -0.3),
                      hand_r=V(0.22, -0.30, 0.20), elb_r=V(-0.3, -0.6, 0.2))
    sweep = dict(hip=V(0.02, 0.0, 0.36), pel=(22, 30, -4), chest=(26, 36, 0), head=(10, -14, 0),
                 foot_r=V(0.02, -0.24, 0.08), knee_r=V(1, -0.5, 0.6), toe_r=V(0.88, -0.1, -0.47),
                 hand_r=V(0.30, -0.36, 0.07), elb_r=V(-0.6, -0.5, 0.3),
                 hand_l=V(0.30, 0.10, 0.80), elb_l=V(-0.2, 0.4, -1),
                 knee_l=V(0, 0.2, 1))
    mid = dict(sweep, foot_l=V(0.55, 0.30, 0.12), toe_l=V(0.6, 0.6, -0.1), knee_l=V(0.3, 0.6, 1),
               hip=V(0.0, 0, 0.38))
    full = dict(sweep, foot_l=V(1.00, 0.10, 0.09), toe_l=V(1, 0.05, 0.05), lext_l=0.999)
    early = dict(sweep, foot_l=V(0.12, 0.30, 0.12), toe_l=V(0.5, 0.6, -0.4), knee_l=V(0.6, 0.6, 1), hip=V(0.0, 0, 0.40))
    return build("crouch_kick", [(1, c, "io"), (3, ant, "io"), (5, early, "l"), (7, mid, "l"), (9, full, "oo"), (12, full, "l"),
                                 (15, dict(mid, foot_l=V(0.45, 0.25, 0.10)), "io"), (19, c, "io")])


@act
def jump():
    st = stance()
    sq = stance(hip=V(-0.05, 0, 0.74), pel=(10, 12, 0), chest=(14, 12, 0), head=(6, 2, 0),
                hand_l=V(0.20, 0.22, 1.00), hand_r=V(0.10, -0.24, 0.95))
    take = stance(hip=V(0.0, 0, 1.04), pel=(10, 0, 0), chest=(14, 2, 0), head=(6, -6, 0),
                  foot_l=V(-0.14, 0.14, 0.13), toe_l=V(0.4, 0.1, -0.9), foot_r=V(0.06, -0.16, 0.13), toe_r=V(0.45, -0.1, -0.9),
                  hand_l=V(0.30, 0.18, 1.52), hand_r=V(0.22, -0.20, 1.45))
    rise = air_pose(foot_l=V(-0.16, 0.15, 0.44), foot_r=V(0.04, -0.16, 0.40), pel=(10, 12, 0), chest=(14, 16, 0))
    top = air_pose()
    fall = air_pose(foot_l=V(-0.12, 0.15, 0.34), foot_r=V(0.06, -0.16, 0.30), pel=(10, 8, 0), chest=(14, 12, 0), head=(6, -6, 0),
                    hand_l=V(0.38, 0.30, 1.28), hand_r=V(0.30, -0.30, 1.20), knee_l=V(1, 0.1, 0.1), knee_r=V(1, -0.1, 0.1))
    land = air_pose(hip=V(0.0, 0, 0.98), pel=(10, 4, 0), chest=(14, 8, 0), head=(6, -4, 0),
                    foot_l=V(-0.20, 0.16, 0.10), toe_l=V(0.6, 0.15, -0.8), foot_r=V(0.12, -0.18, 0.09), toe_r=V(0.65, -0.1, -0.75),
                    knee_l=V(1, 0.15, 0), knee_r=V(1, -0.2, 0), hand_l=V(0.36, 0.26, 1.30), hand_r=V(0.30, -0.24, 1.22))
    return build("jump", [(1, st, "io"), (3, sq, "io"), (5, take, "o"), (9, rise, "o"), (13, top, "o"), (19, top, "l"),
                          (23, fall, "io"), (27, land, "io")])


@act
def jump_kick():
    a = air_pose()
    ch = air_pose(pel=(14, 4, 0), chest=(16, 0, 0), head=(6, -8, 0),
                  foot_l=V(0.10, 0.14, 0.62), knee_l=V(1, 0, 0.6), toe_l=V(0.6, 0.1, -0.7),
                  hand_l=V(0.10, 0.30, 1.30), hand_r=V(0.30, -0.16, 1.26))
    ext = air_pose(pel=(20, -12, 0), chest=(22, -18, 0), head=(8, -4, 0),
                   foot_l=V(0.80, 0.06, 0.44), knee_l=V(0.4, 0, 1), toe_l=V(0.8, 0.0, -0.45), lext_l=0.999,
                   foot_r=V(0.02, -0.16, 0.56), knee_r=V(1, -0.1, 0.5),
                   hand_l=V(-0.18, 0.34, 1.20), elb_l=V(0, 0.4, -1), hand_r=V(0.26, -0.18, 1.32))
    return build("jump_kick", [(1, a, "io"), (3, ch, "io"), (5, dict(ext, foot_l=V(0.5, 0.1, 0.48)), "o"),
                               (7, ext, "oo"), (15, ext, "l")])


@act
def jump_punch():
    a = air_pose()
    ant = air_pose(chest=(8, 18, 0), hand_l=V(0.12, 0.24, 1.36))
    hit = air_pose(pel=(18, 20, 0), chest=(30, 30, 0), head=(10, 2, 0),
                   hand_l=V(0.80, 0.04, 0.98), elb_l=V(-0.1, 0.4, -1), ext_l=0.999, clav_l=(-8, 0, 0),
                   hand_r=V(0.16, -0.18, 1.20))
    ant = _mixp(ant, hit, 0.4); ant["ext_l"] = 0.8
    return build("jump_punch", [(1, a, "io"), (3, ant, "io"), (5, hit, "oo"), (11, hit, "l")])


SPECIAL_LANCAR_FRAME = 21          # frame da action (30 fps) em que a lança sai
@act
def special():
    st = stance()
    rise = stance(hand_l=V(0.34, 0.10, 1.46), elb_l=V(-0.3, 0.5, -1), grip_l="point",
                  hand_r=V(0.02, -0.26, 1.02), elb_r=V(-0.6, -0.5, -0.4), chest=(20, 4, 0), head=(8, 8, 0))
    # traço da runa: losango + corte no plano da tela, na frente do peito
    C = V(0.50, 0.06, 1.46); R = 0.21
    pts = [C + V(0, 0, R), C + V(R, 0, 0), C + V(0, 0, -R), C + V(-R * 0.8, 0, 0), C + V(0.04, 0, R * 0.9),
           C + V(R * 0.9, 0, -R * 0.5)]
    keys = [(1, st, "io"), (4, rise, "io")]
    f = 6
    for p in pts:
        keys.append((f, {"hand_l": p, "elb_l": V(-0.2, 0.6, -1)}, "io")); f += 2
    wind = stance(hip=V(-0.06, 0, 0.88), pel=(6, 2, 0), chest=(4, -2, 0), head=(4, 4, 0),
                  hand_l=V(0.08, 0.16, 1.38), elb_l=V(-0.5, 0.4, -0.6), grip_l="open", wrist_l=(0, -30, 0),
                  hand_r=V(-0.06, -0.26, 1.00))
    fire = stance(hip=V(0.10, 0, 0.86), pel=(18, 8, 0), chest=(30, 6, 0), head=(10, 0, 0),
                  hand_l=V(0.98, 0.00, 1.34), elb_l=V(-0.2, 0.5, -1), ext_l=0.999, grip_l="open", wrist_l=(0, -55, 0),
                  hand_r=V(-0.14, -0.28, 1.00), elb_r=V(-0.6, -0.4, -0.3), clav_l=(-10, 0, 0),
                  foot_r=V(0.22, -0.20, 0.08))
    keys += [(17, wind, "io"), (SPECIAL_LANCAR_FRAME, fire, "oo"),
             (26, dict(fire, hand_l=V(0.92, 0.0, 1.36), hip=V(0.08, 0, 0.87)), "io"),
             (30, stance(hand_l=V(0.6, 0.1, 1.38), grip_l="open"), "io"), (35, stance(), "io")]
    a = build("special", keys)
    a["evento"] = {"lancar": (SPECIAL_LANCAR_FRAME - 1) // 2}
    return a


@act
def knockdown():
    st = stance()
    hit = stance(hip=V(-0.06, 0, 0.92), pel=(10, -12, 0), chest=(12, -30, 0), head=(8, -40, 0),
                 hand_l=V(0.10, 0.40, 1.50), elb_l=V(-0.6, 0.5, -0.4), hand_r=V(0.0, -0.45, 1.40), elb_r=V(-0.6, -0.5, -0.4),
                 grip_l="claw", grip_r="claw")
    stag = stance(hip=V(-0.10, 0, 0.74), pel=(8, -18, 0), chest=(10, -36, 0), head=(8, -30, 0),
                  hand_l=V(-0.15, 0.50, 1.28), elb_l=V(-0.4, 0.5, -0.6), hand_r=V(-0.10, -0.55, 1.20), elb_r=V(-0.4, -0.5, -0.6),
                  foot_r=V(0.24, -0.20, 0.08), foot_l=V(-0.22, 0.18, 0.08), grip_l="claw", grip_r="claw")
    sit = dict(hip=V(-0.09, 0, 0.24), pel=(10, -30, 0, 8), chest=(12, -50, 0, 10), head=(10, -20, 0, 10),
               hand_l=V(-0.50, 0.40, 0.50), elb_l=V(-0.2, 0.5, -0.4), hand_r=V(-0.45, -0.45, 0.45), elb_r=V(-0.2, -0.5, -0.4),
               foot_l=V(0.36, 0.20, 0.10), knee_l=V(0.3, 0.1, 1), toe_l=V(0.7, 0.2, 0.2),
               foot_r=V(0.42, -0.22, 0.16), knee_r=V(0.3, -0.1, 1), toe_r=V(0.75, -0.1, 0.2))
    slam = lying_pose(hip=V(-0.07, 0, 0.18), foot_l=V(0.68, 0.18, 0.50), foot_r=V(0.62, -0.22, 0.62),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -60, 0, 30),
                      hand_l=V(-0.55, 0.50, 0.30), hand_r=V(-0.40, -0.55, 0.32))
    bounce = lying_pose(hip=V(-0.05, 0, 0.21), pel=(0, -78, 0, 16), chest=(0, -74, 0, 20), head=(0, -50, 0, 26),
                        foot_l=V(0.78, 0.16, 0.22), foot_r=V(0.72, -0.22, 0.30))
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    return build("knockdown", [(1, hit, "io"), (4, dict(hit, hip=V(-0.10, 0, 0.88)), "io"), (8, stag, "i"),
                               (12, sit, "i"), (15, slam, "o"), (19, bounce, "io"), (23, lie, "io"), (31, lie, "l")])


@act
def getup():
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    up1 = dict(hip=V(-0.15, 0, 0.22), pel=(8, -40, 0, 8), chest=(12, -30, 0, 10), head=(12, -6, 0, 6),
               hand_l=V(-0.42, 0.36, 0.08), elb_l=V(-0.6, 0.4, 0.2), hand_r=V(-0.38, -0.40, 0.08), elb_r=V(-0.6, -0.4, 0.2),
               foot_l=V(0.40, 0.20, 0.08), knee_l=V(0.4, 0.1, 1), toe_l=V(0.85, 0.2, -0.3),
               foot_r=V(0.30, -0.22, 0.08), knee_r=V(0.4, -0.1, 1), toe_r=V(0.85, -0.1, -0.3),
               grip_l="open", grip_r="open")
    tuck = dict(up1, hip=V(-0.06, 0, 0.36), pel=(16, 10, 0), chest=(22, 30, 0), head=(18, 0, 0),
                foot_l=V(0.08, 0.20, 0.08), foot_r=V(0.04, -0.22, 0.08), knee_l=V(1, 0.3, 0.6), knee_r=V(1, -0.3, 0.6),
                toe_l=V(0.85, 0.2, -0.47), toe_r=V(0.88, -0.1, -0.47),
                hand_l=V(0.10, 0.30, 0.08), elb_l=V(-0.2, 0.5, 0.2), hand_r=V(0.18, -0.36, 0.08), elb_r=V(-0.2, -0.5, 0.2))
    squat = crouch_pose(hip=V(-0.04, 0, 0.52), foot_l=V(-0.20, 0.20, 0.08), foot_r=V(0.16, -0.22, 0.08))
    dx = -0.06      # fase de pé recuada: termina com a bacia sob a origem (= bacia deitada)
    up1, tuck, squat = shift(up1, 0.0, hip_only=True, hip_f=dx), shift(tuck, dx), shift(squat, dx)
    return build("getup", [(1, lie, "io"), (7, up1, "io"), (13, tuck, "io"), (19, squat, "io"),
                           (25, shift(stance(hip=V(0.0, 0, 0.90)), dx), "io"), (29, shift(stance(), dx), "io")])


# ---------- vitória corrigida (mesmo clipe CMU 14_20 do ysolde_anim.py, com giro do tronco limitado)
@act
def victory():
    import retarget as R
    import sprite_common as S
    FIST = GRIP["fist"]
    if "victory" in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions["victory"])
    src = R.import_bvh(D + "014/14_20.bvh")
    a = R.retarget(src, arm, 1690, 1885, name="victory", yaw="auto", finger_curl=FIST, in_place=True, keep_root_xy=True)
    sa = src.animation_data.action if src.animation_data else None
    bpy.data.objects.remove(src, do_unlink=True)
    if sa and sa.name != "victory": bpy.data.actions.remove(sa)
    a.use_fake_user = True
    S.limit_twist(arm, "victory", lim_p=-6, lim_c=4, knee=6, support="thigh_r")
    limit_head(a, 2.0, pitch_max=0.0)
    return a


def limit_head(a, lim, knee=6.0, pitch_max=18.0):
    """mesma ideia do limit_twist para pescoço/cabeça: a cabeça não vira de costas para a câmera."""
    import sprite_common as S
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    sc = bpy.context.scene; P = arm.pose.bones
    arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    fc = {}
    for c in action_get_channelbag_for_slot(a, a.slots[0]).fcurves: fc.setdefault(c.data_path, {})[c.array_index] = c
    G = lambda deg: Quaternion((0, 0, 1), -math.radians(deg))
    upd = []
    for f in range(1, int(a.frame_range[1]) + 1):
        sc.frame_set(f)
        Mh = P["head"].matrix.to_3x3() @ P["head"].bone.matrix_local.to_3x3().inverted()
        yh = S._yaw(Mh)
        dh = S.soft_floor(yh, lim, knee) - yh
        fr = Mh @ Vector((0, -1, 0)); el = math.degrees(math.asin(max(-1, min(1, fr.z))))
        de = -S.soft_floor(-el, -pitch_max, knee) - el            # teto suave na elevação do rosto
        ax = Vector((fr.x, fr.y, 0)).normalized().cross(Vector((0, 0, 1)))
        Pq = lambda deg: Quaternion(ax, math.radians(-deg))
        new = {}
        for b, gt, cp in (("neck_01", Pq(de / 2) @ G(dh / 2), Quaternion()), ("head", Pq(de) @ G(dh), Pq(de / 2) @ G(dh / 2))):
            Ro = P[b].matrix.to_quaternion()
            new[b] = P[b].rotation_quaternion @ (Ro.inverted() @ cp.inverted() @ gt @ Ro)
        upd.append((f, new, dh + de))
    for f, new, dh in upd:
        for b, q in new.items():
            cs = fc['pose.bones["%s"].rotation_quaternion' % b]
            for i in range(4):
                kp = cs[i].keyframe_points[f - 1]; kp.co[1] = q[i]; kp.handle_left[1] = q[i]; kp.handle_right[1] = q[i]
    for d in fc.values():
        for c in d.values(): c.update()
    print("HEAD %s:" % a.name, " ".join("%d:%+.0f" % (u[0], u[2]) for u in upd if abs(u[2]) > 2))


names = ONLY or list(ACTS)
made = {}
for n in names:
    made[n] = ACTS[n]()
arm.animation_data.action = None
# relatório: alcance (pico) de mãos/pés nas ações de golpe, à frente da bacia do 1o quadro (no plano do personagem)
def report(name, bone):
    a = bpy.data.actions[name]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    sc = bpy.context.scene; n = int(a.frame_range[1]); best = (-9, 0)
    sc.frame_set(1); p0 = arm.pose.bones["pelvis"].head.copy()
    for f in range(1, n + 1, 2):
        sc.frame_set(f); pb = arm.pose.bones[bone]; m = (pb.head + pb.tail) / 2
        fw = -(m.y - p0.y)
        if fw > best[0]: best = (fw, (f - 1) // 2, m.z)
    print("ALCANCE %s %s: %.2f m no quadro %d (altura %.2f)" % (name, bone, best[0], best[1], best[2]))
for n, b in (("crouch_punch", "hand_l"), ("crouch_kick", "foot_l"), ("jump_kick", "foot_l"), ("jump_punch", "hand_l"),
             ("special", "hand_l")):
    if n in made: report(n, b)
arm.animation_data.action = None
tmp = BL + ".sf_tmp.blend"
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
os.replace(tmp, BL)
print("SALVO", BL, sorted(a.name for a in bpy.data.actions))
