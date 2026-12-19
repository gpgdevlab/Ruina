"""Vespera — todas as 23 ações da luta arcade, feitas à mão (poses-chave + IK), com as ASAS controladas por pose.

uso: /home/ruina/bvenv/bin/python vespera_anim.py [-- acao1 acao2 ...]
Lê out/vespera/v_geo.blend (ou v_final.blend se já existir e só algumas ações forem pedidas) e grava
out/vespera/v_final.blend (escrita atômica).

Sistema de poses igual em espírito ao da Ysolde (cópia própria): V(frente, x, z) — frente = -Y do Blender (direita
da tela), x = +X do Blender (lado esquerdo dela, longe da câmera), z = altura; câmera do lado -X. Golpes com
braço/perna ESQUERDA para o tronco abrir para a câmera no impacto. yaw>0 = peito virado para a câmera.
Asas: "wing" = abertura 0 (dobradas em telhado nas costas, como manto) .. 1 (abertas em leque, para cima e
para trás); "wwrap" = asas envolvendo o corpo pela frente (casulo da intro). Dobradas, elas pendem com a gravidade
e nunca furam o chão (giram para trás).
Jeito dela: na ponta dos pés, guarda alta com mãos abertas em lâmina (esquerda na frente, direita baixa),
flutuante, giros e chutes altos; as asas reagem a cada golpe.
"""
import sys, os, math
import bpy
from mathutils import Vector, Quaternion, Matrix

OUTD = "/home/ruina/work/out/vespera/"
BL_IN = OUTD + "v_geo.blend"; BL = OUTD + "v_final.blend"
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.wm.open_mainfile(filepath=BL if (ONLY and os.path.exists(BL)) else BL_IN)
arm = bpy.data.objects["Vespera"]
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
FOLD = 0.40; RIBS = [-4.0, 16.0, 40.0, 70.0]; WLEN = 1.02


def V(f, x, z): return Vector((x, -f, z))
def Qax(ax, deg): return Quaternion(Vector(ax), math.radians(deg))


def ori(a):
    yaw, pitch, roll, twist = (list(a) + [0, 0, 0, 0])[:4]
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
    return S + dv * a + p * h, S + dv * dist, p


N0 = {}
for s in "lr":
    u0 = (H0["lowerarm_" + s] - H0["upperarm_" + s]).normalized(); f0 = (H0["hand_" + s] - H0["lowerarm_" + s]).normalized()
    N0["arm_" + s] = u0.cross(f0).normalized()
    t0 = (H0["calf_" + s] - H0["thigh_" + s]).normalized()
    N0["leg_" + s] = Vector((0, -1, 0)).cross(t0).normalized()

Qr = lambda ax, a: Quaternion(ax, math.radians(a))
GRIP = {"fist": {}, "open": {}, "claw": {}, "fan": {}}
for s in "lr":
    for i, f in enumerate(("index", "middle", "ring", "pinky")):
        for k, a in ((1, 75), (2, 95), (3, 60)):
            GRIP["fist"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), a)
            GRIP["open"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), (8, 6, 4)[k - 1])          # mão em lâmina
            GRIP["claw"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), (25, 40, 30)[k - 1])
            GRIP["fan"][f"{f}_0{k}_{s}"] = Qr((0, 0, 1), (-12 + 8 * i) * (1 if s == "l" else -1) if k == 1 else 0) @ Qr((1, 0, 0), 5)
    for g, vals in (("fist", (30, 30, 40)), ("open", (5, 10, 10)), ("claw", (10, 20, 20)), ("fan", (-10, 0, 0))):
        for k, a in enumerate(vals):
            GRIP[g][f"thumb_0{k + 1}_{s}"] = Qr((1, 0, 0), a)

# ---------------- asas: referenciais em repouso
WREST = {}
for s, sx in (("l", 1), ("r", -1)):
    ax = D0["wing_root_" + s]
    rib1 = D0["wing_rib3_" + s]
    outv = (rib1 - ax * rib1.dot(ax)).normalized()
    nrm = ax.cross(outv).normalized()
    A = Vector((sx * 0.52, 0.42, 0.74)).normalized()                 # eixo aberto: fora, trás, cima
    O = Vector((sx * 0.10, 0.80, -0.55)); O = (O - A * O.dot(A)).normalized()   # posterior para trás/baixo
    Qopen = (basis_from(A, O) @ basis_from(ax, outv).transposed()).to_quaternion()
    WREST[s] = dict(ax=ax, outv=outv, nrm=nrm, sx=sx, Qopen=Qopen, spin=ax.cross(outv).normalized())


def wing_rot(s, P, Rm, Hm):
    """rotações (espaço do armature) da raiz e das costelas da asa s."""
    w = WREST[s]; a = max(0.0, min(1.2, P.get("wing", 0.0))); wrap = P.get("wwrap", 0.0)
    Dc = Rm["spine_03"] @ R0["spine_03"].inverted()
    Qw = Quaternion().slerp(w["Qopen"], min(a, 1.0))
    if wrap:
        Qw = Qax((0, 0, 1), -w["sx"] * 115 * wrap) @ Qax(w["outv"], 0) @ Qw
    Ratt = Dc @ Qw
    d = Ratt @ w["ax"]
    # gravidade (só dobrada): o manto de asas pende para baixo-trás
    back = Dc @ Vector((0, 1, 0)); back.z = 0
    back = back.normalized() if back.length > 1e-4 else Vector((0, 1, 0))
    g = 0.65 * max(0.0, 1 - 2.2 * a) * (1 - wrap)
    if g > 0:
        dg = (Vector((0, 0, -1)) + back * 0.20).normalized()
        Rg = d.rotation_difference(dg)
        Ratt = Quaternion().slerp(Rg, g) @ Ratt
        d = Ratt @ w["ax"]
    # chão: a ponta não desce abaixo de 0.10 m (gira para trás e para cima)
    hz = Hm["wing_root_" + s].z if "wing_root_" + s in Hm else None
    if hz is not None:
        need = 0.10
        if hz + d.z * WLEN < need:
            # eixo lateral fixo: ângulo positivo leva a ponta de baixo para trás (contínuo entre quadros)
            kax = back.cross(Vector((0, 0, 1))).normalized()
            lo, hi = 0.0, 150.0
            for _ in range(22):
                mid = (lo + hi) / 2
                dd = Quaternion(kax, math.radians(mid)) @ d
                if hz + dd.z * WLEN < need: lo = mid
                else: hi = mid
            Rf = Quaternion(kax, math.radians(hi))
            Ratt = Rf @ Ratt
    out = {"wing_root_" + s: Ratt @ R0["wing_root_" + s]}
    for k, ph in enumerate(RIBS):
        spread = math.radians(ph * (1 - FOLD) * min(a, 1.0) + P.get("wfan", 0.0) * ph / 70.0)
        out["wing_rib%d_%s" % (k, s)] = Ratt @ Quaternion(w["spin"], spread) @ R0["wing_rib%d_%s" % (k, s)]
    return out


def solve(P):
    Rm, Hm, pend = {}, {}, {}
    Qp = ori(P["pel"]); Qc = ori(P["chest"]); Qh = ori(P.get("head", P["chest"]))
    for n in ORDER:
        p = PAR[n]
        if p is None: Hm[n] = H0[n].copy()
        elif n == "pelvis": Hm[n] = P["hip"].copy()
        else: Hm[n] = Hm[p] + (Rm[p] @ R0[p].inverted()) @ (H0[n] - H0[p])
        inherit = (Rm[p] @ REL[n]) if p else R0[n]
        if n == "pelvis": R = Qp @ R0[n]
        elif n in ("spine_01", "spine_02", "spine_03"):
            w = {"spine_01": 1 / 3, "spine_02": 2 / 3, "spine_03": 1.0}[n]; R = Qp.slerp(Qc, w) @ R0[n]
        elif n == "neck_01": R = Qc.slerp(Qh, 0.5) @ R0[n]
        elif n == "head": R = Qh @ R0[n]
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
        elif n.startswith("wing_root_"):
            pend.update(wing_rot(n[-1], P, Rm, Hm | {n: Hm[n]}))
            R = pend[n]
        elif n in pend: R = pend[n]
        elif n.startswith("hand_"):
            R = inherit
            w = P.get("wrist_" + n[-1])
            if w: R = ori(w) @ R
        else:
            R = inherit
            g = GRIP[P.get("grip_" + n[-1], "open")] if n[-1] in "lr" else {}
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
    out, cur = [], {}
    for f, d, e in keys:
        cur = dict(cur); cur.update(d); out.append((f, cur, e))
    return out


def sample(keys, f):
    if f <= keys[0][0]: return keys[0][1]
    for (fa, A, _), (fb, B, e) in zip(keys, keys[1:]):
        if fa <= f <= fb:
            t = EASE[e]((f - fa) / (fb - fa)) if fb > fa else 1.0
            return {k: lerp_val(A[k], B.get(k, A[k]), t) for k in set(A) | set(B) if k in A}
    return keys[-1][1]


def _fcurves(act):
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    return action_get_channelbag_for_slot(act, act.slots[0]).fcurves


def build(name, keys, nframes=None, loop=False, offset=None, **props):
    if name in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[name])
    keys = expand(keys)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data.action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    _prev.clear()
    last = nframes or keys[-1][0]
    if loop: last = keys[-1][0] - 1
    for f in range(1, last + 1):
        P = dict(sample(keys, f))
        for k in ("wing", "wwrap", "wfan"): P.setdefault(k, 0.0)
        if offset: P = offset(f, P)
        key_pose(P, f)
    for fc in _fcurves(act):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    for k, v in props.items(): act[k] = v
    print("ACTION", name, last, "quadros")
    return act


# ============================================================ poses-base
def stance(**kw):
    """guarda: na ponta dos pés, peito aberto para a câmera, mão esquerda em lâmina alta à frente, direita baixa."""
    P = dict(hip=V(0.0, 0.0, 0.88), pel=(20, 3, 0), chest=(30, 5, -3), head=(14, -4, 0),
             hand_l=V(0.40, 0.12, 1.38), elb_l=V(-0.3, 0.7, -1), wrist_l=(0, -15, 0),
             hand_r=V(0.20, -0.20, 1.06), elb_r=V(-0.5, -0.6, -1), wrist_r=(0, -25, 0),
             foot_l=V(-0.25, 0.15, 0.115), knee_l=V(1, 0.25, 0), toe_l=V(0.55, 0.15, -0.83),
             foot_r=V(0.23, -0.14, 0.125), knee_r=V(1, -0.15, 0), toe_r=V(0.50, -0.05, -0.86),
             grip_l="open", grip_r="open", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wing=0.06)
    P.update(kw); return P


def crouch_pose(**kw):
    P = dict(hip=V(-0.06, 0.0, 0.50), pel=(20, 24, 0), chest=(28, 30, 0), head=(12, -12, 0),
             hand_l=V(0.40, 0.14, 0.98), elb_l=V(-0.2, 0.6, -1), wrist_l=(0, -15, 0),
             hand_r=V(0.26, -0.20, 0.82), elb_r=V(-0.3, -0.6, -1), wrist_r=(0, -20, 0),
             foot_l=V(-0.26, 0.18, 0.11), knee_l=V(1, 0.4, 0.4), toe_l=V(0.55, 0.15, -0.83),
             foot_r=V(0.26, -0.18, 0.10), knee_r=V(1, -0.3, 0.3), toe_r=V(0.80, -0.1, -0.6),
             grip_l="open", grip_r="open", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wing=0.10)
    P.update(kw); return P


def air_pose(**kw):
    P = dict(hip=V(0.0, 0.0, 1.00), pel=(20, 16, 0), chest=(28, 20, 0), head=(12, -12, 0),
             hand_l=V(0.34, 0.18, 1.30), elb_l=V(-0.2, 0.6, -1), hand_r=V(0.22, -0.18, 1.12), elb_r=V(-0.3, -0.5, -1),
             foot_l=V(-0.18, 0.15, 0.70), knee_l=V(1, 0.1, 0.6), toe_l=V(0.2, 0.1, -0.98),
             foot_r=V(-0.02, -0.15, 0.62), knee_r=V(1, -0.1, 0.6), toe_r=V(0.3, -0.1, -0.95),
             grip_l="open", grip_r="open", wing=0.45)
    P.update(kw); return P


def lying_pose(**kw):
    P = dict(hip=V(-0.30, 0.0, 0.17), pel=(0, -86, 0, 22), chest=(0, -88, 0, 26), head=(0, -72, 0, 30),
             hand_l=V(-0.80, 0.42, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.62, -0.46, 0.10), elb_r=V(0, -0.6, -0.4),
             foot_l=V(0.58, 0.18, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.25, 0.9),
             foot_r=V(0.50, -0.20, 0.14), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_l="claw", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wing=0.25)
    P.update(kw); return P


def shift(P, df, hip_only=False):
    P = dict(P)
    for k in (("hip",) if hip_only else ("hip", "hand_l", "hand_r", "foot_l", "foot_r")):
        P[k] = P[k] + V(df, 0, 0)
    return P


def add(P, **kw):
    """soma vetores/ângulos aos campos de P."""
    P = dict(P)
    for k, v in kw.items():
        if isinstance(v, Vector): P[k] = P[k] + v
        elif isinstance(v, tuple):
            a = list(P[k]) + [0] * (4 - len(P[k])); P[k] = tuple(x + y for x, y in zip(a, list(v) + [0] * (4 - len(v))))
        else: P[k] = P[k] + v
    return P


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


# ============================================================ ações em pé
@act
def idle():
    base = stance()
    N = 24
    def osc(f, P):
        t = 2 * math.pi * (f - 1) / N
        s, c = math.sin(t), math.cos(t)
        P = add(P, hip=V(0.005 * c, 0, 0.016 * s), chest=(2 * c, 2.0 * s, 1.5 * c), head=(0, -1.5 * s, -2 * c),
                hand_l=V(0.02 * c, 0, 0.025 * s), hand_r=V(-0.015 * s, 0, 0.02 * c))
        P["wing"] = 0.06 + 0.07 * max(0.0, math.sin(2 * t)) ** 2       # asas estremecem duas vezes por ciclo
        P["foot_l"] = base["foot_l"]; P["foot_r"] = base["foot_r"]
        return P
    return build("idle", [(1, base, "l"), (N + 1, base, "l")], loop=True, offset=osc)


def walk(name, sgn):
    N = 20; base = stance()
    stride = 0.30
    def foot(f, phase, center, side_x, zbase, toe):
        u = ((f - 1) / N + phase) % 1.0
        if u < 0.62:      # apoio: desliza para trás (para quem anda de frente)
            k = u / 0.62; df = stride * (0.5 - k); lift = 0.0
        else:             # balanço: volta flutuando
            k = (u - 0.62) / 0.38; k2 = k * k * (3 - 2 * k); df = stride * (-0.5 + k2); lift = 0.09 * math.sin(math.pi * k)
        return V(center + sgn * df, side_x, zbase + lift), lift
    def gait(f, P):
        t = 2 * math.pi * (f - 1) / N
        fl, ll = foot(f, 0.5, -0.22, 0.14, 0.115, base["toe_l"])
        fr, lr = foot(f, 0.0, 0.20, -0.13, 0.125, base["toe_r"])
        P = dict(P); P["foot_l"] = fl; P["foot_r"] = fr
        P["toe_l"] = V(0.45 + 0.4 * ll / 0.09, 0.15, -0.86); P["toe_r"] = V(0.45 + 0.4 * lr / 0.09, -0.05, -0.86)
        P = add(P, hip=V(0.0, 0, 0.022 * math.cos(2 * t)), chest=(3 * math.sin(t), 2 + 1.5 * math.cos(2 * t) * sgn, 0),
                hand_l=V(0.03 * math.sin(t), 0, 0.02 * math.cos(2 * t)), hand_r=V(-0.03 * math.sin(t), 0, 0.015 * math.cos(2 * t)),
                head=(0, -1.5 * math.cos(2 * t), 0))
        P["wing"] = (0.10 if sgn > 0 else 0.22) + 0.06 * math.sin(2 * t)
        return P
    b = stance(pel=(20, 5 if sgn > 0 else 0, 0), chest=(30, 9 if sgn > 0 else 0, -3))
    return build(name, [(1, b, "l"), (N + 1, b, "l")], loop=True, offset=gait)


@act
def walk_fwd(): return walk("walk_fwd", 1)
@act
def walk_back(): return walk("walk_back", -1)


@act
def jab():
    """(17/12, golpes naturais) jab de lâmina com a mão de PERTO (direita, lado do pé da frente) no rosto: pequena
    preparação, o pé da frente desliza, ombro direito à frente, braço estica e gira; a esquerda guarda o queixo."""
    st = stance()
    ant = stance(hip=V(-0.012, 0, 0.868), pel=(22, 4, 0), chest=(34, 6, -3),
                 hand_r=V(0.13, -0.18, 1.20), elb_r=V(-0.6, -0.5, -0.7), wrist_r=(0, -35, 0),
                 hand_l=V(0.30, 0.08, 1.44), wing=0.03)
    hit = stance(hip=V(0.10, -0.01, 0.868), pel=(8, 8, 0), chest=(6, 13, -2), head=(8, -6, 0),
                 hand_r=V(1.05, -0.08, 1.50), elb_r=V(-0.2, -0.6, -1), ext_r=0.999, wrist_r=(0, 0, 0), clav_r=(-18, 0, 0),
                 hand_l=V(0.18, 0.04, 1.47), elb_l=V(-0.3, 0.7, -1), wrist_l=(0, -30, 0),
                 foot_r=V(0.34, -0.14, 0.125), foot_l=V(-0.23, 0.15, 0.13), toe_l=V(0.45, 0.15, -0.88), wing=0.16)
    rec = add(stance(hip=V(0.03, 0, 0.875), hand_r=V(0.55, -0.14, 1.36), hand_l=V(0.30, 0.08, 1.42),
                     chest=(20, 8, -3), pel=(15, 4, 0), foot_r=V(0.27, -0.14, 0.125)), wing=0.08)
    # rodada "corpo normal" (17/12): chaves nos quadros ímpares (= sprites), passagem com o cotovelo dobrado
    mid = mix_p(ant, hit, 0.5); mid["ext_r"] = 0.75
    return build("jab", [(1, st, "io"), (3, ant, "io"), (5, mid, "l"), (7, hit, "oo"), (9, add(hit, hand_r=V(0.015, 0, -0.005)), "l"),
                         (11, rec, "io"), (13, st, "io")])


@act
def cross():
    """(17/12) direto com a mão de LONGE (esquerda): carrega (quadril e ombro giram para trás, mão na bochecha,
    calcanhar de trás no chão) e explode girando ~50 graus para a câmera, pelve avança e baixa, calcanhar de trás
    sobe e gira na bola do pé; a direita volta ao queixo; as asas abrem no impacto."""
    st = stance()
    load = stance(hip=V(-0.05, 0, 0.865), pel=(6, 6, 0), chest=(8, 10, -2), head=(8, -4, 0),
                  hand_l=V(0.10, 0.10, 1.50), elb_l=V(-0.5, 0.4, -1), wrist_l=(0, -40, 0),
                  hand_r=V(0.30, -0.16, 1.30), elb_r=V(-0.4, -0.6, -1),
                  foot_l=V(-0.27, 0.15, 0.075), toe_l=V(0.86, 0.12, -0.49), knee_l=V(1, 0.35, -0.1), wing=0.02)
    hit = stance(hip=V(0.16, 0, 0.835), pel=(44, 12, 0), chest=(60, 22, -2), head=(26, -12, 0),
                 hand_l=V(1.12, 0.00, 1.52), elb_l=V(-0.2, 0.6, -1), ext_l=0.999, wrist_l=(0, -10, 0), clav_l=(12, 0, 0),
                 hand_r=V(0.16, -0.08, 1.46), elb_r=V(-0.3, -0.6, -1), wrist_r=(0, -30, 0),
                 foot_r=V(0.29, -0.14, 0.125), knee_r=V(1, -0.2, 0.35),
                 foot_l=V(-0.19, 0.12, 0.14), toe_l=V(0.40, -0.18, -0.90), knee_l=V(1, -0.2, 0.3), wing=0.45)
    mid = mix_p(load, hit, 0.5); mid["ext_l"] = 0.75
    return build("cross", [(1, st, "io"), (3, mix_p(st, load, 0.5), "io"), (5, load, "io"), (7, mid, "l"),
                           (9, hit, "oo"), (11, add(hit, hand_l=V(0.02, 0, -0.01)), "l"),
                           (16, mix_p(hit, st, 0.45), "io"), (21, st, "io")])


@act
def kick_front():
    """(17/12) chute frontal com a perna de trás (esquerda): o peso passa para o pé da frente, joelho sobe encolhido
    (câmara), estende empurrando o quadril com o tronco recuando e os braços equilibrando, recolhe à câmara e pousa."""
    st = stance()
    w = stance(hip=V(0.05, -0.03, 0.90), pel=(24, 6, 0), chest=(32, 6, -2),
               foot_l=V(-0.22, 0.14, 0.15), toe_l=V(0.35, 0.12, -0.93), wing=0.08)
    ch = stance(hip=V(0.05, -0.03, 0.92), pel=(24, 0, 0), chest=(30, 2, -2), head=(14, -2, 0),
                foot_l=V(0.12, 0.10, 0.56), knee_l=V(1, 0.1, 0.6), toe_l=V(0.45, 0.1, -0.89),
                foot_r=V(0.23, -0.14, 0.125), knee_r=V(1, -0.2, 0.1),
                hand_l=V(0.28, 0.22, 1.36), hand_r=V(0.24, -0.24, 1.22), wing=0.14)
    ext = stance(hip=V(0.11, -0.02, 0.93), pel=(30, -16, 0), chest=(36, -14, 2), head=(18, 4, 0),
                 foot_l=V(1.02, 0.06, 1.14), knee_l=V(0.4, 0, 1), toe_l=V(0.60, 0.0, 0.80), lext_l=0.999,
                 foot_r=V(0.23, -0.14, 0.125), knee_r=V(1, -0.2, 0.1),
                 hand_l=V(-0.06, 0.40, 1.24), elb_l=V(-0.5, 0.5, -0.6), hand_r=V(0.26, -0.30, 1.24), wing=0.32)
    opening = mix_p(ch, ext, 0.5); opening["lext_l"] = 0.8
    return build("kick_front", [(1, st, "io"), (3, w, "io"), (5, ch, "o"), (7, opening, "l"), (9, ext, "oo"),
                                (11, add(ext, foot_l=V(0.02, 0, 0.01)), "l"), (13, opening, "io"),
                                (15, add(ch, foot_l=V(0.04, 0, 0.02)), "io"),
                                (17, mix_p(ch, st, 0.6), "io"), (21, st, "io")])


@act
def kick_round():
    """(17/12) chute alto circular com a perna de trás (esquerda): encolhe, o joelho sobe de lado, o pé de apoio gira
    ~90 graus (calcanhar para o alvo), o quadril vira, o tronco tomba para trás, a canela chicoteia na altura da
    cabeça, passa do alvo, recolhe à câmara e pousa; o braço esquerdo vai para trás e as asas se abrem."""
    st = stance()
    dip = stance(hip=V(-0.02, 0, 0.855), pel=(28, 10, 0), chest=(36, 12, -3), head=(14, -6, 0),
                 foot_l=V(-0.27, 0.15, 0.12), knee_l=V(1, 0.35, -0.1),
                 hand_l=V(0.32, 0.16, 1.40), hand_r=V(0.22, -0.20, 1.18), wing=0.10)
    chm = stance(hip=V(0.03, -0.04, 0.92), pel=(48, -6, -8), chest=(52, -8, -10), head=(24, 0, -4),
                 foot_l=V(0.05, 0.42, 0.72), knee_l=V(0.3, 1, 0.5), toe_l=V(0.3, 0.5, -0.8),
                 foot_r=V(0.23, -0.14, 0.125), toe_r=V(0.25, -0.40, -0.88), knee_r=V(0.7, -0.7, 0.2),
                 hand_l=V(-0.05, 0.40, 1.34), elb_l=V(-0.5, 0.5, -0.4), hand_r=V(0.26, -0.26, 1.36), wing=0.40)
    imp = stance(hip=V(0.08, -0.04, 0.93), pel=(62, -22, -14), chest=(64, -24, -18), head=(30, 8, -6),
                 foot_l=V(1.00, 0.00, 1.64), knee_l=V(0.3, 0.6, 1), toe_l=V(0.7, -0.2, 0.6), lext_l=0.999,
                 foot_r=V(0.23, -0.14, 0.125), toe_r=V(-0.05, -0.50, -0.86), knee_r=V(0.2, -1, 0.1),
                 hand_l=V(-0.30, 0.40, 1.15), elb_l=V(-0.5, 0.5, -0.2), hand_r=V(0.24, -0.34, 1.40), wing=0.75)
    thru = add(imp, foot_l=V(-0.38, -0.30, -0.42), pel=(4, 6, 4), toe_r=V(-0.10, 0, 0), wing=0.05)
    rech = stance(hip=V(0.02, -0.03, 0.91), pel=(36, -4, -2), chest=(42, -4, -4), head=(18, -2, 0),
                  foot_l=V(0.12, 0.12, 0.62), knee_l=V(1, 0.2, 0.6), toe_l=V(0.4, 0.1, -0.9),
                  foot_r=V(0.23, -0.14, 0.125), toe_r=V(0.35, -0.30, -0.89), knee_r=V(1, -0.4, 0.1),
                  hand_l=V(0.20, 0.30, 1.34), hand_r=V(0.22, -0.24, 1.22), wing=0.35)
    turn = mix_p(chm, imp, 0.45); turn["lext_l"] = 0.75
    return build("kick_round", [(1, st, "io"), (3, dip, "io"), (5, mix_p(dip, chm, 0.6), "o"), (7, chm, "l"),
                                (9, turn, "l"), (11, imp, "oo"),
                                (14, add(imp, foot_l=V(0.02, -0.06, -0.03)), "l"), (17, thru, "io"),
                                (21, rech, "io"), (24, mix_p(rech, st, 0.6), "io"), (28, st, "io")])


def mix_p(A, B, t):
    return {k: lerp_val(A[k], B.get(k, A[k]), t) for k in A}


@act
def hit_high():
    st = stance()
    h = stance(hip=V(-0.08, 0, 0.88), pel=(16, -8, 0), chest=(18, -20, 0), head=(10, -32, 6),
               hand_l=V(0.22, 0.30, 1.48), elb_l=V(-0.6, 0.5, -0.4), hand_r=V(0.06, -0.34, 1.30), grip_l="claw", grip_r="claw", wing=0.45)
    return build("hit_high", [(1, st, "o"), (3, h, "oo"), (7, add(h, hip=V(0.03, 0, 0.01), wing=-0.2), "io"), (12, st, "io")])


@act
def hit_low():
    st = stance()
    h = stance(hip=V(-0.10, 0, 0.84), pel=(16, 22, 0), chest=(20, 40, 0), head=(12, 20, 0),
               hand_l=V(0.22, 0.10, 1.00), elb_l=V(0.2, 0.6, -1), hand_r=V(0.12, -0.14, 0.94), grip_l="claw", grip_r="claw",
               foot_l=V(-0.26, 0.14, 0.11), wing=0.35)
    return build("hit_low", [(1, st, "o"), (3, h, "oo"), (7, add(h, hip=V(0.03, 0, 0.02), wing=-0.15), "io"), (12, st, "io")])


@act
def block():
    b = stance(hip=V(-0.05, 0, 0.88), pel=(18, 6, 0), chest=(24, 12, 0), head=(10, 14, 0),
               hand_l=V(0.26, 0.04, 1.50), elb_l=V(0.6, 0.4, -1), wrist_l=(0, -50, 0),
               hand_r=V(0.24, -0.06, 1.30), elb_r=V(0.6, -0.4, -1), wrist_r=(0, -50, 0), wing=0.0, wwrap=0.25)
    return build("block", [(1, stance(), "io"), (3, b, "o"), (6, b, "l")])


@act
def knockdown():
    st = stance()
    hit = stance(hip=V(-0.08, 0, 0.92), pel=(16, -12, 0), chest=(18, -30, 0), head=(12, -40, 0),
                 hand_l=V(0.10, 0.40, 1.52), elb_l=V(-0.6, 0.5, -0.4), hand_r=V(0.0, -0.45, 1.42), elb_r=V(-0.6, -0.5, -0.4),
                 grip_l="claw", grip_r="claw", wing=0.6)
    stag = stance(hip=V(-0.18, 0, 0.74), pel=(12, -18, 0), chest=(14, -36, 0), head=(10, -30, 0),
                  hand_l=V(-0.25, 0.50, 1.30), elb_l=V(-0.4, 0.5, -0.6), hand_r=V(-0.20, -0.55, 1.20), elb_r=V(-0.4, -0.5, -0.6),
                  foot_r=V(0.18, -0.20, 0.10), foot_l=V(-0.32, 0.18, 0.10), grip_l="claw", grip_r="claw", wing=0.8)
    sit = dict(hip=V(-0.24, 0, 0.26), pel=(10, -30, 0, 8), chest=(12, -50, 0, 10), head=(10, -20, 0, 10),
               hand_l=V(-0.66, 0.40, 0.52), elb_l=V(-0.2, 0.5, -0.4), hand_r=V(-0.60, -0.45, 0.47), elb_r=V(-0.2, -0.5, -0.4),
               foot_l=V(0.22, 0.20, 0.12), knee_l=V(0.3, 0.1, 1), toe_l=V(0.7, 0.2, 0.2),
               foot_r=V(0.28, -0.22, 0.18), knee_r=V(0.3, -0.1, 1), toe_r=V(0.75, -0.1, 0.2), wing=0.7)
    slam = lying_pose(hip=V(-0.30, 0, 0.18), foot_l=V(0.44, 0.18, 0.50), foot_r=V(0.38, -0.22, 0.62),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -60, 0, 30),
                      hand_l=V(-0.80, 0.50, 0.30), hand_r=V(-0.64, -0.55, 0.32), wing=0.5)
    bounce = lying_pose(hip=V(-0.29, 0, 0.21), pel=(0, -78, 0, 18), chest=(0, -74, 0, 22), head=(0, -50, 0, 26),
                        foot_l=V(0.54, 0.16, 0.22), foot_r=V(0.48, -0.22, 0.30), wing=0.4)
    lie = lying_pose()
    return build("knockdown", [(1, hit, "io"), (4, add(hit, hip=V(-0.05, 0, -0.03)), "io"), (8, stag, "i"),
                               (12, sit, "i"), (15, slam, "o"), (19, bounce, "io"), (23, lie, "io"), (31, lie, "l")])


@act
def getup():
    """levanta flutuando: as asas batem e erguem o corpo até a guarda (continua do knockdown)."""
    lie = lying_pose()
    up1 = dict(lie, hip=V(-0.34, 0, 0.24), pel=(8, -50, 0, 10), chest=(12, -36, 0, 12), head=(14, -10, 0, 8),
               hand_l=V(-0.66, 0.36, 0.10), elb_l=V(-0.6, 0.4, 0.2), hand_r=V(-0.62, -0.40, 0.10), elb_r=V(-0.6, -0.4, 0.2),
               foot_l=V(0.20, 0.20, 0.10), knee_l=V(0.4, 0.1, 1), toe_l=V(0.85, 0.2, -0.3),
               foot_r=V(0.12, -0.22, 0.10), knee_r=V(0.4, -0.1, 1), toe_r=V(0.85, -0.1, -0.3), grip_l="open", grip_r="open", wing=0.7)
    kneel = crouch_pose(hip=V(-0.26, 0, 0.46), foot_l=V(-0.44, 0.18, 0.10), foot_r=V(-0.10, -0.20, 0.10),
                        hand_l=V(0.0, 0.30, 0.70), hand_r=V(-0.05, -0.30, 0.60), wing=1.0)
    rise = stance(hip=V(-0.22, 0, 1.00), pel=(20, -2, 0), chest=(30, -6, 0), head=(14, -10, 0),
                  foot_l=V(-0.42, 0.14, 0.20), toe_l=V(0.3, 0.1, -0.95), foot_r=V(-0.04, -0.13, 0.22), toe_r=V(0.3, -0.1, -0.95),
                  hand_l=V(0.10, 0.40, 1.50), elb_l=V(-0.3, 0.6, -0.5), hand_r=V(-0.10, -0.40, 1.40), elb_r=V(-0.3, -0.6, -0.5), wing=0.9)
    land = shift(stance(hip=V(0.0, 0, 0.88), wing=0.25), -0.22)
    end = shift(stance(), -0.22)
    return build("getup", [(1, lie, "io"), (6, up1, "io"), (12, kneel, "io"), (18, rise, "o"), (24, land, "io"), (28, end, "io")],
                 origem_de="knockdown")


@act
def victory():
    """abre as asas por completo e paira, girando devagar as mãos; pés descalçam do chão."""
    st = stance()
    gather = stance(hip=V(-0.02, 0, 0.84), pel=(30, 10, 0), chest=(40, 18, 0), head=(20, 18, 0),
                    hand_l=V(0.16, 0.08, 1.20), hand_r=V(0.14, -0.10, 1.14), elb_l=V(-0.3, 0.6, -1), elb_r=V(-0.3, -0.6, -1),
                    wrist_l=(0, -40, 0), wrist_r=(0, -40, 0), wing=0.0, wwrap=0.30)
    open_ = stance(hip=V(0.0, 0, 1.06), pel=(30, -2, 0), chest=(40, -10, 0), head=(22, -16, 0),
                   hand_l=V(0.10, 0.50, 1.62), elb_l=V(-0.3, 0.6, -0.4), hand_r=V(0.06, -0.52, 1.58), elb_r=V(-0.3, -0.6, -0.4),
                   grip_l="fan", grip_r="fan",
                   foot_l=V(-0.10, 0.10, 0.20), toe_l=V(0.25, 0.05, -0.97), knee_l=V(1, 0.1, 0.2),
                   foot_r=V(0.04, -0.10, 0.26), toe_r=V(0.25, -0.05, -0.97), knee_r=V(1, -0.1, 0.3), wing=1.05)
    N0, N = 18, 44
    def hover(f, P):
        if f <= N0: return P
        t = 2 * math.pi * (f - N0) / 26.0
        P = add(P, hip=V(0, 0, 0.03 * math.sin(t)), hand_l=V(0, 0, 0.03 * math.sin(t + 0.6)), hand_r=V(0, 0, 0.03 * math.sin(t + 0.9)))
        P["wing"] = 1.0 - 0.12 * (0.5 + 0.5 * math.cos(2 * t))
        return P
    return build("victory", [(1, st, "io"), (6, gather, "io"), (N0, open_, "o"), (N, open_, "l")], offset=hover, chao="livre")


@act
def intro():
    """surge envolta nas asas como um casulo, ergue-se e desdobra as asas, depois assume a guarda."""
    coc = crouch_pose(hip=V(0.0, 0, 0.62), pel=(20, 20, 0), chest=(30, 36, 0), head=(10, 30, 0),
                      hand_l=V(0.12, 0.08, 1.10), hand_r=V(0.10, -0.10, 1.04), elb_l=V(0, 0.4, -1), elb_r=V(0, -0.4, -1),
                      foot_l=V(-0.12, 0.14, 0.11), foot_r=V(0.10, -0.13, 0.11), wing=0.0, wwrap=0.85)
    stand = stance(hip=V(0.0, 0, 0.93), pel=(20, 2, 0), chest=(30, 14, 0), head=(12, 20, 0),
                   hand_l=V(0.14, 0.08, 1.30), hand_r=V(0.12, -0.10, 1.26), elb_l=V(0, 0.4, -1), elb_r=V(0, -0.4, -1),
                   foot_l=V(-0.14, 0.14, 0.115), foot_r=V(0.12, -0.13, 0.125), wing=0.0, wwrap=0.75)
    unf = stance(hip=V(0.0, 0, 0.98), pel=(24, -4, 0), chest=(36, -10, 0), head=(16, -14, 0),
                 hand_l=V(0.30, 0.50, 1.40), elb_l=V(-0.3, 0.6, -0.5), hand_r=V(0.20, -0.52, 1.36), elb_r=V(-0.3, -0.6, -0.5),
                 grip_l="fan", grip_r="fan", foot_l=V(-0.16, 0.14, 0.15), foot_r=V(0.14, -0.13, 0.16), wing=1.0, wwrap=0.0)
    return build("intro", [(1, coc, "l"), (6, coc, "io"), (12, stand, "io"), (18, unf, "o"), (24, unf, "l"),
                           (30, stance(wing=0.3), "io"), (34, stance(), "io")])


# ============================================================ agachada
@act
def crouch():
    base = crouch_pose()
    def breath(f, P):
        s = math.sin(2 * math.pi * (f - 1) / 16)
        P = add(P, hip=V(0, 0, 0.010 * s), chest=(0, 2.0 * s, 0), hand_l=V(0, 0, 0.014 * s), hand_r=V(0, 0, 0.010 * s))
        P["wing"] = 0.10 + 0.05 * max(0, s)
        return P
    return build("crouch", [(1, base, "l"), (17, base, "l")], loop=True, offset=breath)


@act
def crouch_down():
    return build("crouch_down", [(1, stance(), "io"), (3, crouch_pose(hip=V(-0.03, 0, 0.64)), "o"), (5, crouch_pose(), "io")])


@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.10, 0, 0.47), pel=(18, 16, 0), chest=(24, 22, 0), head=(10, 14, 0),
                      hand_l=V(0.28, 0.06, 1.08), elb_l=V(0.6, 0.3, -1), wrist_l=(0, -50, 0),
                      hand_r=V(0.24, -0.08, 0.92), elb_r=V(0.7, -0.4, -1), wrist_r=(0, -50, 0), wing=0.05, wwrap=0.2)
    return build("crouch_block", [(1, crouch_pose(), "io"), (3, blk, "o"), (6, blk, "l")])


@act
def crouch_punch():
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.08, 0, 0.49), chest=(20, 28, 0), hand_l=V(0.20, 0.18, 0.98), wrist_l=(0, -30, 0))
    hit = crouch_pose(hip=V(0.04, 0, 0.51), pel=(28, 22, 0), chest=(42, 22, 0), head=(14, -6, 0),
                      hand_l=V(0.95, 0.03, 0.96), elb_l=V(-0.1, 0.5, -1), ext_l=0.999, wrist_l=(0, 0, 0),
                      hand_r=V(0.18, -0.20, 0.86), clav_l=(-8, 0, 0), wing=0.18)
    ant = mix_p(ant, hit, 0.3); ant["ext_l"] = 0.8
    return build("crouch_punch", [(1, c, "io"), (3, ant, "io"), (5, hit, "oo"), (8, hit, "l"),
                                  (11, crouch_pose(hand_l=V(0.5, 0.15, 0.98)), "io"), (13, c, "io")])


@act
def crouch_kick():
    """rasteira em giro baixo: mãos no chão, a perna esquerda varre rente ao chão."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.06, 0, 0.42), pel=(16, 30, 0), chest=(20, 38, 0),
                      hand_r=V(0.24, -0.30, 0.10), elb_r=V(-0.3, -0.6, 0.2), hand_l=V(0.34, 0.20, 0.12), elb_l=V(-0.3, 0.6, 0.2),
                      foot_l=V(-0.30, 0.22, 0.10), knee_l=V(0.5, 0.8, 0.2), wing=0.2)
    sweep = dict(hip=V(0.00, 0.0, 0.34), pel=(30, 30, -6), chest=(34, 38, -4), head=(14, -16, 0),
                 foot_r=V(0.02, -0.24, 0.09), knee_r=V(1, -0.5, 0.6), toe_r=V(0.88, -0.1, -0.47),
                 hand_r=V(0.30, -0.36, 0.07), elb_r=V(-0.6, -0.5, 0.3), hand_l=V(0.32, 0.14, 0.10), elb_l=V(-0.4, 0.6, 0.3),
                 knee_l=V(0, 0.2, 1), wing=0.35)
    mid = dict(sweep, foot_l=V(0.40, 0.45, 0.12), toe_l=V(0.4, 0.8, -0.1), knee_l=V(0.3, 0.8, 1))
    full = dict(sweep, foot_l=V(1.04, 0.10, 0.09), toe_l=V(1, 0.05, 0.05), lext_l=0.999, wing=0.5)
    early = dict(sweep, foot_l=V(0.10, 0.40, 0.12), toe_l=V(0.4, 0.8, -0.3), knee_l=V(0.5, 0.8, 1))
    return build("crouch_kick", [(1, c, "io"), (3, ant, "io"), (5, early, "l"), (7, mid, "l"), (9, full, "oo"), (12, full, "l"),
                                 (15, dict(mid, foot_l=V(0.45, 0.25, 0.10)), "io"), (19, c, "io")])


# ============================================================ no ar
@act
def jump():
    st = stance()
    sq = stance(hip=V(-0.04, 0, 0.74), pel=(20, 14, 0), chest=(28, 16, 0), head=(12, 2, 0),
                hand_l=V(0.20, 0.24, 1.00), hand_r=V(0.10, -0.26, 0.94), wing=0.15)
    take = stance(hip=V(0.0, 0, 1.04), pel=(20, 0, 0), chest=(30, -2, 0), head=(14, -8, 0),
                  foot_l=V(-0.14, 0.14, 0.16), toe_l=V(0.3, 0.1, -0.95), foot_r=V(0.06, -0.14, 0.16), toe_r=V(0.3, -0.1, -0.95),
                  hand_l=V(0.20, 0.40, 1.60), hand_r=V(0.10, -0.42, 1.54), elb_l=V(-0.3, 0.6, -0.4), elb_r=V(-0.3, -0.6, -0.4), wing=0.95)
    rise = air_pose(foot_l=V(-0.16, 0.15, 0.44), foot_r=V(0.04, -0.16, 0.40), wing=0.25)
    top = air_pose(wing=0.75)
    fall = air_pose(foot_l=V(-0.12, 0.15, 0.32), foot_r=V(0.06, -0.15, 0.28), pel=(20, 6, 0), chest=(28, 10, 0),
                    hand_l=V(0.30, 0.34, 1.34), hand_r=V(0.22, -0.34, 1.24), knee_l=V(1, 0.1, 0.1), knee_r=V(1, -0.1, 0.1), wing=0.55)
    land = air_pose(hip=V(0.0, 0, 0.96), pel=(20, 4, 0), chest=(30, 8, 0), head=(14, -4, 0),
                    foot_l=V(-0.20, 0.15, 0.12), toe_l=V(0.5, 0.15, -0.85), foot_r=V(0.14, -0.15, 0.12), toe_r=V(0.5, -0.1, -0.85),
                    knee_l=V(1, 0.15, 0), knee_r=V(1, -0.2, 0), hand_l=V(0.34, 0.26, 1.32), hand_r=V(0.24, -0.24, 1.18), wing=0.35)
    return build("jump", [(1, st, "io"), (3, sq, "io"), (5, take, "o"), (9, rise, "o"), (13, top, "o"), (17, air_pose(wing=0.3), "io"),
                          (21, top, "io"), (25, fall, "io"), (29, land, "io")])


@act
def jump_kick():
    """voadora em diagonal para baixo com a perna esquerda, asas abertas planando."""
    a = air_pose()
    ch = air_pose(pel=(26, 6, 0), chest=(30, 2, 0), foot_l=V(0.10, 0.14, 0.66), knee_l=V(1, 0, 0.6), toe_l=V(0.6, 0.1, -0.7),
                  hand_l=V(0.08, 0.32, 1.32), hand_r=V(0.26, -0.18, 1.28), wing=0.3)
    ext = air_pose(pel=(30, -14, 0), chest=(34, -18, 0), head=(14, -2, 0),
                   foot_l=V(0.84, 0.06, 0.40), knee_l=V(0.4, 0, 1), toe_l=V(0.8, 0.0, -0.45), lext_l=0.999,
                   foot_r=V(-0.04, -0.15, 0.58), knee_r=V(1, -0.1, 0.5),
                   hand_l=V(-0.22, 0.36, 1.26), elb_l=V(0, 0.4, -1), hand_r=V(0.20, -0.20, 1.36), wing=0.95)
    return build("jump_kick", [(1, a, "io"), (3, ch, "io"), (5, dict(ext, foot_l=V(0.5, 0.1, 0.48), wing=0.6), "o"),
                               (7, ext, "oo"), (15, ext, "l")])


@act
def jump_punch():
    a = air_pose()
    ant = air_pose(chest=(20, 14, 0), hand_l=V(0.10, 0.26, 1.42), wrist_l=(0, -30, 0), wing=0.6)
    hit = air_pose(pel=(26, 20, 0), chest=(40, 30, 0), head=(14, 2, 0),
                   hand_l=V(0.82, 0.04, 0.96), elb_l=V(-0.1, 0.5, -1), ext_l=0.999, clav_l=(-8, 0, 0),
                   hand_r=V(0.12, -0.20, 1.18), wing=0.25)
    ant = mix_p(ant, hit, 0.4); ant["ext_l"] = 0.8
    return build("jump_punch", [(1, a, "io"), (3, ant, "io"), (5, hit, "oo"), (11, hit, "l")])


SPECIAL_LANCAR_FRAME = 15          # frame da action (30 fps) em que a nuvem sai
@act
def special():
    """PÓ DO ECLIPSE: encolhe-se cruzando os braços, depois abre de uma vez braços e asas soltando o pó à frente."""
    st = stance()
    gather = stance(hip=V(-0.06, 0, 0.82), pel=(26, 12, 0), chest=(34, 22, 0), head=(16, 20, 0),
                    hand_l=V(0.14, -0.06, 1.30), elb_l=V(0.2, 0.5, -1), hand_r=V(0.16, 0.10, 1.20), elb_r=V(0.2, -0.5, -1),
                    wrist_l=(0, -40, 0), wrist_r=(0, -40, 0), wing=0.0, wwrap=0.35)
    deep = add(gather, hip=V(-0.02, 0, -0.04), chest=(0, 4, 0), wwrap=0.10)
    burst = stance(hip=V(0.10, 0, 0.95), pel=(30, -6, 0), chest=(42, -12, 0), head=(20, -12, 0),
                   hand_l=V(0.78, 0.30, 1.62), elb_l=V(-0.2, 0.6, -0.6), ext_l=0.999, wrist_l=(0, -40, 0),
                   hand_r=V(0.60, -0.36, 1.48), elb_r=V(-0.2, -0.6, -0.6), ext_r=0.999, wrist_r=(0, -40, 0),
                   grip_l="fan", grip_r="fan", foot_r=V(0.30, -0.13, 0.12), toe_l=V(0.4, 0.15, -0.9), wing=1.15)
    hold = add(burst, hip=V(0.01, 0, 0.01), wing=-0.08)
    keys = [(1, st, "io"), (5, gather, "io"), (11, deep, "io"), (SPECIAL_LANCAR_FRAME, burst, "oo"),
            (21, hold, "l"), (27, stance(hip=V(0.05, 0, 0.90), wing=0.5), "io"), (33, st, "io")]
    a = build("special", keys)
    a["evento"] = {"lancar": (SPECIAL_LANCAR_FRAME - 1) // 2}
    return a


names = ONLY or list(ACTS)
made = {n: ACTS[n]() for n in names}
arm.animation_data.action = None


def report(name, bone):
    a = bpy.data.actions[name]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    n = int(a.frame_range[1]); best = (-9, 0, 0)
    sc = bpy.context.scene; sc.frame_set(1); p0 = arm.pose.bones["pelvis"].head.copy()
    for f in range(1, n + 1, 2):
        sc.frame_set(f); pb = arm.pose.bones[bone]; m = (pb.head + pb.tail) / 2
        fw = -(m.y - p0.y)
        if fw > best[0]: best = (fw, (f - 1) // 2, m.z)
    print("ALCANCE %s %s: %.2f m no quadro %d (altura %.2f)" % (name, bone, best[0], best[1], best[2]))
for n, b in (("jab", "hand_r"), ("cross", "hand_l"), ("kick_front", "foot_l"), ("kick_round", "foot_l"),
             ("crouch_punch", "hand_l"), ("crouch_kick", "foot_l"), ("jump_kick", "foot_l"), ("jump_punch", "hand_l"),
             ("special", "hand_l")):
    if n in made: report(n, b)
arm.animation_data.action = None
tmp = BL + ".tmp.blend"
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
os.replace(tmp, BL)
print("SALVO", BL, sorted(a.name for a in bpy.data.actions))
