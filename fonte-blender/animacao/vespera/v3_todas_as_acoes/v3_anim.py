"""Vespera — 3a passada (anim3, 18/12). Todas as 23 ações refeitas do zero (poses-chave + IK), lógica de movimento
das folhas de referência (SF2): perfil, antecipação curta, membro TOTALMENTE esticado no ativo, peso entrando, pé de
apoio fixo, bacia em rampa. Asas: modelo contínuo (abertura filtrada no tempo, máx. ~20 graus por desenho; giro do
tronco amortecido para a asa não virar de lado nem de frente). Pétalas da saia: pesos refeitos em gradiente suave.
Base: v_final.blend original (só leitura). Saída: /root/anim3/vespera/anim_v3.blend.
uso: ~/bvenv/bin/python v3_anim.py [-- acao1 acao2 ...]
Convenção V(frente, x, z): frente = -Y do Blender (direita da tela), x = +X (lado esquerdo dela, longe da câmera).
Câmera do lado -X (perto = lado direito dela). yaw>0 = peito virado para a câmera; perfil puro = yaw -20.
"""
import sys, os, math
import bpy
from mathutils import Vector, Quaternion, Matrix

SRC = "/root/blends6/out/vespera/v_final.blend"
DST = "/root/anim3/vespera/anim_v3.blend"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BASE_BLEND = os.environ.get("V3_BASE", SRC)
bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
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




WING_YAW_FOLLOW = 0.35      # a asa acompanha só 35% do giro do tronco em torno da vertical (não vira de frente/de lado)
WING_TILT_FOLLOW = 0.55     # e só 55% da inclinação do tronco (curvar/tombar não chicoteia a asa); deitada: 1.0


def _ss(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def wing_rot(s, P, Rm, Hm):
    """rotações (espaço do armature) da raiz e das costelas da asa s. 'wing' 0 = dobrada nas costas, 1 = aberta."""
    w = WREST[s]; a = max(0.0, min(1.2, P.get("wing", 0.0))); wrap = P.get("wwrap", 0.0)
    Dc = Rm["spine_03"] @ R0["spine_03"].inverted()
    tw = Quaternion((Dc.w, 0.0, 0.0, Dc.z)); tw.normalize()          # giro em torno da vertical
    swing = Dc @ tw.inverted()
    swing = Quaternion().slerp(swing, max(0.0, min(1.0, P.get("wfollow", WING_TILT_FOLLOW))))
    Dw = swing @ Quaternion().slerp(tw, WING_YAW_FOLLOW)
    Qw = Quaternion().slerp(w["Qopen"], min(a, 1.0))
    if wrap:
        Qw = Qax((0, 0, 1), -w["sx"] * 115 * wrap) @ Qw
    Ratt = Dw @ Qw
    d = Ratt @ w["ax"]
    back = Dw @ Vector((0, 1, 0)); back.z = 0
    back = back.normalized() if back.length > 1e-4 else Vector((0, 1, 0))
    g = 0.55 * (1.0 - _ss(a / 0.55)) * (1 - wrap)                     # gravidade contínua (sem degrau)
    if g > 0:
        dg = (Vector((0, 0, -1)) + back * 0.20).normalized()
        Rg = d.rotation_difference(dg)
        Ratt = Quaternion().slerp(Rg, g) @ Ratt
        d = Ratt @ w["ax"]
    hz = Hm["wing_root_" + s].z if "wing_root_" + s in Hm else None
    if hz is not None:
        need = 0.10
        if hz + d.z * WLEN < need:
            kax = back.cross(Vector((0, 0, 1))).normalized()
            lo, hi = 0.0, 150.0
            for _ in range(22):
                mid = (lo + hi) / 2
                dd = Quaternion(kax, math.radians(mid)) @ d
                if hz + dd.z * WLEN < need: lo = mid
                else: hi = mid
            Ratt = Quaternion(kax, math.radians(hi)) @ Ratt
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




DMAX = float(os.environ.get("V3_DMAX", "0.055"))   # variação máx. da abertura da asa por quadro de 30 fps


def _filter_wings(Ps):
    """atraso + limite de velocidade na abertura/envolvimento das asas (nada estala de um desenho para o outro)."""
    for k, scale in (("wing", 1.0), ("wwrap", 1.4), ("wfan", 0.02)):
        y = Ps[0][k]
        for P in Ps:
            t = P[k]
            step = 0.6 * (t - y)
            lim = DMAX / scale
            step = max(-lim, min(lim, step))
            y = y + step
            P[k] = y


def build(name, keys, nframes=None, loop=False, offset=None, lag=True, **props):
    if name in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[name])
    keys = expand(keys)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data.action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    _prev.clear()
    last = nframes or keys[-1][0]
    if loop: last = keys[-1][0] - 1
    Ps = []
    for f in range(1, last + 1):
        P = dict(sample(keys, f))
        for k in ("wing", "wwrap", "wfan"): P.setdefault(k, 0.0)
        if offset: P = offset(f, P)
        Ps.append(P)
    if lag and not loop: _filter_wings(Ps)
    for f, P in enumerate(Ps, 1):
        key_pose(P, f)
    for fc in _fcurves(act):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    for k, v in props.items(): act[k] = v
    WLOG[name] = [round(P["wing"], 3) for P in Ps[::2]]
    print("ACTION", name, last, "quadros")
    return act


WLOG = {}


def mix_p(A, B, t):
    return {k: lerp_val(A[k], B.get(k, A[k]), t) for k in A}


def add(P, **kw):
    P = dict(P)
    for k, v in kw.items():
        if isinstance(v, Vector): P[k] = P[k] + v
        elif isinstance(v, tuple):
            a = list(P[k]) + [0] * (4 - len(P[k])); P[k] = tuple(x + y for x, y in zip(a, list(v) + [0] * (4 - len(v))))
        else: P[k] = P[k] + v
    return P


def shift(P, df):
    P = dict(P)
    for k in ("hip", "hand_l", "hand_r", "foot_l", "foot_r"): P[k] = P[k] + V(df, 0, 0)
    return P


# ============================================================ poses-base (guarda nova, de perfil)
WB = float(os.environ.get("V3_WB", "0.32"))      # abertura de repouso das asas: meio abertas, sempre legíveis atrás dela


def stance(**kw):
    """guarda: na ponta dos pés, tronco quase de perfil (3/4), mão esquerda em lâmina alta à frente (longe da câmera,
    na frente do rosto), mão direita perto do queixo/costelas (lado da câmera), base ~0,58x a altura da bacia."""
    P = dict(hip=V(-0.01, 0.0, 0.87), pel=(6, 4, 0), chest=(12, 7, -2), head=(4, -6, 0),
             hand_l=V(0.40, 0.10, 1.37), elb_l=V(-0.4, 0.5, -1), wrist_l=(0, -15, 0),
             hand_r=V(0.22, -0.15, 1.20), elb_r=V(-0.4, -0.7, -1), wrist_r=(0, -25, 0),
             foot_l=V(-0.27, 0.14, 0.115), knee_l=V(1, 0.2, 0), toe_l=V(0.55, 0.12, -0.83),
             foot_r=V(0.24, -0.13, 0.125), knee_r=V(1, -0.15, 0), toe_r=V(0.50, -0.05, -0.86),
             grip_l="open", grip_r="open", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wing=WB, wfollow=WING_TILT_FOLLOW)
    P.update(kw); return P


def crouch_pose(**kw):
    P = dict(hip=V(-0.05, 0.0, 0.50), pel=(6, 24, 0), chest=(12, 26, 0), head=(4, -14, 0),
             hand_l=V(0.40, 0.12, 0.98), elb_l=V(-0.3, 0.6, -1), wrist_l=(0, -15, 0),
             hand_r=V(0.26, -0.18, 0.84), elb_r=V(-0.3, -0.6, -1), wrist_r=(0, -20, 0),
             foot_l=V(-0.28, 0.16, 0.11), knee_l=V(1, 0.3, 0.4), toe_l=V(0.55, 0.15, -0.83),
             foot_r=V(0.26, -0.16, 0.10), knee_r=V(1, -0.3, 0.3), toe_r=V(0.80, -0.1, -0.6),
             grip_l="open", grip_r="open", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wing=WB - 0.04, wfollow=WING_TILT_FOLLOW)
    P.update(kw); return P


def air_pose(**kw):
    """no ar, compacta: joelhos recolhidos, guarda, asas meio abertas planando (igual ao meio do pulo)."""
    P = dict(hip=V(0.0, 0.0, 1.00), pel=(6, 14, 0), chest=(10, 16, 0), head=(4, -10, 0),
             hand_l=V(0.36, 0.12, 1.34), elb_l=V(-0.3, 0.6, -1), hand_r=V(0.22, -0.16, 1.18), elb_r=V(-0.3, -0.6, -1),
             foot_l=V(-0.10, 0.13, 0.62), knee_l=V(1, 0.1, 0.6), toe_l=V(0.3, 0.1, -0.95),
             foot_r=V(0.06, -0.13, 0.56), knee_r=V(1, -0.1, 0.6), toe_r=V(0.35, -0.1, -0.93),
             grip_l="open", grip_r="open", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wing=0.62, wfollow=WING_TILT_FOLLOW)
    P.update(kw); return P


def lying_pose(**kw):
    P = dict(hip=V(-0.30, 0.0, 0.17), pel=(0, -86, 0, 22), chest=(0, -88, 0, 26), head=(0, -72, 0, 30),
             hand_l=V(-0.80, 0.30, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.62, -0.34, 0.10), elb_r=V(0, -0.6, -0.4),
             foot_l=V(0.58, 0.14, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.2, 0.9),
             foot_r=V(0.50, -0.16, 0.14), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_l="claw", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wing=0.30, wfollow=1.0)
    P.update(kw); return P


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


# ============================================================ em pé
@act
def idle():
    base = stance(); N = 24
    def osc(f, P):
        t = 2 * math.pi * (f - 1) / N; s, c = math.sin(t), math.cos(t)
        P = add(P, hip=V(0.004 * c, 0, 0.012 * s), chest=(1.5 * c, 1.5 * s, 1.0 * c), head=(0, -1.0 * s, -1.5 * c),
                hand_l=V(0.012 * c, 0, 0.018 * s), hand_r=V(-0.010 * s, 0, 0.015 * c))
        P["wing"] = WB + 0.05 * math.sin(t)          # as asas respiram junto (uma vez por ciclo, suave)
        P["foot_l"] = base["foot_l"]; P["foot_r"] = base["foot_r"]
        return P
    return build("idle", [(1, base, "l"), (N + 1, base, "l")], loop=True, offset=osc)


def walk(name, sgn):
    N = 20; base = stance(); stride = 0.30
    def foot(f, phase, center, side_x, zbase):
        u = ((f - 1) / N + phase) % 1.0
        if u < 0.6:
            k = u / 0.6; df = stride * (0.5 - k); lift = 0.0
        else:
            k = (u - 0.6) / 0.4; k2 = k * k * (3 - 2 * k); df = stride * (-0.5 + k2); lift = 0.08 * math.sin(math.pi * k)
        return V(center + sgn * df, side_x, zbase + lift), lift
    def gait(f, P):
        t = 2 * math.pi * (f - 1) / N
        fl, ll = foot(f, 0.5, -0.24, 0.14, 0.115)
        fr, lr = foot(f, 0.0, 0.21, -0.13, 0.125)
        P = dict(P); P["foot_l"] = fl; P["foot_r"] = fr
        P["toe_l"] = V(0.45 + 0.4 * ll / 0.08, 0.12, -0.86); P["toe_r"] = V(0.45 + 0.4 * lr / 0.08, -0.05, -0.86)
        P = add(P, hip=V(0.0, 0, 0.018 * math.cos(2 * t)), chest=(2 * math.sin(t), 1.5 * math.cos(2 * t), 0),
                hand_l=V(0.02 * math.sin(t), 0, 0.015 * math.cos(2 * t)), hand_r=V(-0.02 * math.sin(t), 0, 0.012 * math.cos(2 * t)),
                head=(0, -1.0 * math.cos(2 * t), 0))
        P["wing"] = WB + (0.0 if sgn > 0 else 0.06) + 0.04 * math.sin(2 * t)
        return P
    b = stance(pel=(6, 6 if sgn > 0 else 2, 0), chest=(12, 9 if sgn > 0 else 4, -2))
    return build(name, [(1, b, "l"), (N + 1, b, "l")], loop=True, offset=gait)


@act
def walk_fwd(): return walk("walk_fwd", 1)
@act
def walk_back(): return walk("walk_back", -1)


@act
def jab():
    """soco fraco com a mão da frente (esquerda): antecipação curta, braço TODO esticado na altura do ombro, ombro e
    tronco entram 10 graus, pé da frente desliza 6 cm; a direita fica no queixo. 1 desenho de ida, 2 no ativo, 2 de volta."""
    st = stance()
    ant = stance(hip=V(-0.03, 0, 0.86), chest=(15, 8, -2), hand_l=V(0.30, 0.08, 1.32), elb_l=V(-0.6, 0.5, -0.8),
                 wrist_l=(0, -25, 0), hand_r=V(0.20, -0.14, 1.26))
    hit = stance(hip=V(0.07, 0, 0.865), pel=(12, 4, 0), chest=(20, 6, -2), head=(8, -4, 0),
                 hand_l=V(1.10, 0.04, 1.38), elb_l=V(-0.1, 0.6, -1), ext_l=0.999, wrist_l=(0, 0, 0), clav_l=(14, 0, 0),
                 hand_r=V(0.18, -0.12, 1.32), foot_r=V(0.30, -0.13, 0.125), wing=WB + 0.06)
    hold = add(hit, hand_l=V(0.03, 0, -0.01), hip=V(0.01, 0, 0))
    r1 = mix_p(hit, st, 0.5); r1["ext_l"] = 0.85
    return build("jab", [(1, st, "io"), (3, ant, "o"), (5, hit, "l"), (7, hold, "io"), (9, r1, "io"),
                         (11, mix_p(hit, st, 0.85), "io"), (13, st, "io")])


@act
def cross():
    """soco forte com a mão de trás (direita, lado da câmera): carrega o ombro para trás com a mão na bochecha, passo
    de 12 cm, a bacia avança e baixa, o ombro direito vai inteiro para a frente, calcanhar de trás sobe; a esquerda
    sobe para a frente do rosto. Volta em 4 desenhos, a bacia em rampa."""
    st = stance()
    load = stance(hip=V(-0.05, 0, 0.86), pel=(12, 4, 0), chest=(22, 8, -2), head=(8, -4, 0),
                  hand_r=V(0.10, -0.20, 1.36), elb_r=V(-0.5, -0.6, -0.8), wrist_r=(0, -40, 0),
                  hand_l=V(0.34, 0.10, 1.40), toe_l=V(0.78, 0.1, -0.6), wing=WB - 0.04)
    hit = stance(hip=V(0.22, 0, 0.83), pel=(-6, 9, 0), chest=(-14, 13, -2), head=(0, -6, 0),
                 hand_r=V(1.40, -0.04, 1.37), elb_r=V(-0.1, -0.6, -1), ext_r=0.999, wrist_r=(0, 0, 0), clav_r=(-26, 0, 0),
                 hand_l=V(0.32, 0.12, 1.44), elb_l=V(-0.3, 0.6, -1), wrist_l=(0, -35, 0),
                 foot_r=V(0.40, -0.13, 0.125), knee_r=V(1, -0.2, 0.2),
                 foot_l=V(-0.17, 0.12, 0.15), toe_l=V(0.40, -0.05, -0.91), knee_l=V(1, 0.1, 0.25), wing=WB + 0.16)
    mid = mix_p(load, hit, 0.5); mid["ext_r"] = 0.72
    hold = add(hit, hand_r=V(0.03, 0, -0.01), hip=V(0.01, 0, 0))
    r1 = mix_p(hit, st, 0.3); r1["ext_r"] = 0.85
    return build("cross", [(1, st, "io"), (3, mix_p(st, load, 0.55), "io"), (5, load, "io"), (7, mid, "l"), (9, hit, "l"),
                           (11, hold, "io"), (13, r1, "io"), (15, mix_p(hit, st, 0.55), "io"),
                           (18, mix_p(hit, st, 0.82), "io"), (21, st, "io")])


@act
def kick_front():
    """chute médio com a perna de trás (esquerda): a bacia passa por cima do pé da frente (que fica fixo), o joelho
    recolhe na frente do corpo, a perna estica INTEIRA na altura do quadril, o tronco inclina para trás e os braços
    equilibram; recolhe o joelho e pousa; a bacia volta em rampa."""
    st = stance()
    w = stance(hip=V(0.09, -0.03, 0.89), pel=(4, 2, 0), chest=(10, 4, -2),
               foot_l=V(-0.24, 0.13, 0.16), toe_l=V(0.40, 0.1, -0.91), wing=WB + 0.04)
    ch = stance(hip=V(0.17, -0.04, 0.92), pel=(-4, -4, 0), chest=(4, -4, -2), head=(4, 0, 0),
                foot_l=V(0.24, 0.06, 0.60), knee_l=V(1, 0, 0.6), toe_l=V(0.55, 0, -0.83),
                knee_r=V(1, -0.2, 0.05),
                hand_l=V(0.27, 0.20, 1.33), hand_r=V(0.18, -0.22, 1.22), wing=WB + 0.10)
    ext = stance(hip=V(0.18, -0.03, 0.93), pel=(-8, -14, 0), chest=(0, -14, -2), head=(6, 2, 0),
                 foot_l=V(1.12, 0.02, 1.16), knee_l=V(0.3, 0, 1), toe_l=V(0.75, 0, 0.6), lext_l=0.999,
                 knee_r=V(1, -0.2, 0.05),
                 hand_l=V(0.14, 0.27, 1.28), elb_l=V(-0.5, 0.5, -0.6), hand_r=V(0.24, -0.25, 1.27), wing=WB + 0.22)
    opening = mix_p(ch, ext, 0.5); opening["lext_l"] = 0.85
    rech = add(ch, foot_l=V(0.05, 0, 0.03))
    low = stance(hip=V(0.13, -0.03, 0.90), foot_l=V(0.0, 0.10, 0.30), knee_l=V(1, 0.1, 0.4), toe_l=V(0.5, 0.1, -0.85),
                 hand_l=V(0.34, 0.14, 1.36), wing=WB + 0.08)
    down = stance(hip=V(0.07, -0.01, 0.88), foot_l=V(-0.25, 0.135, 0.13), wing=WB + 0.04)
    pull = mix_p(ext, rech, 0.5); pull["lext_l"] = 0.9
    return build("kick_front", [(1, st, "io"), (3, w, "io"), (5, ch, "o"), (7, ext, "l"),
                                (9, add(ext, foot_l=V(0.03, 0, 0.01)), "io"), (11, pull, "io"), (13, rech, "io"),
                                (15, low, "io"), (17, down, "io"), (19, mix_p(down, st, 0.6), "io"), (21, st, "io")])


@act
def kick_round():
    """chute alto (forte) com a perna de trás: afunda, a bacia passa para o pé da frente, o joelho sobe recolhido na
    frente do corpo, o pé de apoio gira na ponta, a perna estica INTEIRA na altura da cabeça com o tronco tombado para
    trás, passa um pouco do alvo, recolhe e pousa; tudo no plano da tela."""
    st = stance()
    dip = stance(hip=V(0.02, 0, 0.85), chest=(14, 10, -2), toe_l=V(0.70, 0.1, -0.7), wing=WB - 0.02)
    sh = stance(hip=V(0.15, -0.03, 0.90), pel=(-2, 0, -2), chest=(6, -2, -4),
                foot_l=V(-0.06, 0.10, 0.36), knee_l=V(1, 0.1, 0.5), toe_l=V(0.4, 0.1, -0.9),
                knee_r=V(1, -0.25, 0.1), hand_l=V(0.30, 0.20, 1.34), wing=WB + 0.08)
    ch = stance(hip=V(0.17, -0.03, 0.93), pel=(-10, -8, -6), chest=(-2, -14, -8), head=(4, 6, -2),
                foot_l=V(0.20, 0.05, 0.90), knee_l=V(0.8, 0, 1), toe_l=V(0.6, 0, -0.4),
                toe_r=V(0.30, -0.35, -0.88), knee_r=V(1, -0.3, 0.1),
                hand_l=V(0.02, 0.30, 1.30), elb_l=V(-0.5, 0.5, -0.6), hand_r=V(0.22, -0.24, 1.36), wing=WB + 0.22)
    imp = stance(hip=V(0.16, -0.03, 0.94), pel=(-14, -24, -10), chest=(-6, -26, -12), head=(6, 12, -4),
                 foot_l=V(1.05, 0.0, 1.66), knee_l=V(0.2, 0, 1), toe_l=V(0.8, 0, 0.55), lext_l=0.999,
                 toe_r=V(0.10, -0.45, -0.88), knee_r=V(1, -0.35, 0.1),
                 hand_l=V(-0.16, 0.32, 1.20), elb_l=V(-0.5, 0.5, -0.2), hand_r=V(0.20, -0.30, 1.42), wing=WB + 0.40)
    half = mix_p(ch, imp, 0.5); half["lext_l"] = 0.85
    over = add(imp, foot_l=V(-0.06, 0, -0.08))
    rech = add(ch, foot_l=V(0.04, 0, -0.04), wing=0.05, hand_l=V(-0.10, 0, -0.04))
    low = stance(hip=V(0.13, -0.03, 0.90), foot_l=V(0.0, 0.10, 0.40), knee_l=V(1, 0.1, 0.45), toe_l=V(0.5, 0.1, -0.85),
                 toe_r=V(0.40, -0.15, -0.88), hand_l=V(0.12, 0.24, 1.32), wing=WB + 0.12)
    pull = mix_p(over, rech, 0.5); pull["lext_l"] = 0.9
    down = stance(hip=V(0.07, -0.01, 0.88), foot_l=V(-0.25, 0.135, 0.13), wing=WB + 0.06)
    return build("kick_round", [(1, st, "io"), (3, dip, "io"), (5, sh, "io"), (7, ch, "o"), (9, half, "l"), (11, imp, "l"),
                                (13, add(imp, foot_l=V(0.03, 0, 0.02)), "io"), (15, over, "io"), (17, pull, "io"),
                                (19, rech, "io"), (21, low, "io"), (23, down, "io"), (25, mix_p(down, st, 0.6), "io"),
                                (27, st, "io")])


@act
def hit_high():
    """acerto alto: a cabeça e o tronco vão para trás, a bacia recua, as mãos se abrem; volta dobrando na cintura."""
    st = stance()
    h = stance(hip=V(-0.09, 0, 0.87), pel=(6, -6, 0), chest=(8, -22, 0), head=(4, -30, 4),
               hand_l=V(0.02, 0.24, 1.56), elb_l=V(0.2, 0.5, 0.6), hand_r=V(-0.06, -0.26, 1.44), elb_r=V(0.2, -0.5, 0.4),
               grip_l="claw", grip_r="claw", foot_r=V(0.22, -0.13, 0.125), wing=WB + 0.18)
    h2 = add(h, hip=V(-0.03, 0, -0.01), chest=(0, -4, 0), head=(0, -4, 0))
    bend = stance(hip=V(-0.07, 0, 0.86), chest=(10, 16, 0), head=(4, 8, 0), hand_l=V(0.32, 0.14, 1.30),
                  hand_r=V(0.18, -0.16, 1.14), wing=WB + 0.10)
    return build("hit_high", [(1, st, "o"), (3, h, "o"), (5, h2, "io"), (8, bend, "io"), (11, st, "io")])


@act
def hit_low():
    """acerto baixo/no corpo: dobra na cintura para a frente, a cabeça desce, a bacia vai para trás."""
    st = stance()
    h = stance(hip=V(-0.11, 0, 0.84), pel=(6, 18, 0), chest=(10, 40, 0), head=(4, 20, 0),
               hand_l=V(0.24, 0.10, 1.02), elb_l=V(0.2, 0.6, -1), hand_r=V(0.16, -0.12, 0.96), grip_l="claw", grip_r="claw",
               foot_l=V(-0.29, 0.14, 0.11), wing=WB + 0.16)
    h2 = add(h, hip=V(-0.02, 0, -0.01), chest=(0, 4, 0))
    return build("hit_low", [(1, st, "o"), (3, h, "o"), (5, h2, "io"), (8, mix_p(h, st, 0.5), "io"), (11, st, "io")])


@act
def block():
    """defesa de perfil: os dois antebraços em pé na frente do rosto, queixo baixo, asas um pouco à frente."""
    b = stance(hip=V(-0.05, 0, 0.86), pel=(6, 6, 0), chest=(12, 10, 0), head=(4, 12, 0),
               hand_l=V(0.27, 0.08, 1.50), elb_l=V(0.5, 0.4, -1), wrist_l=(0, -50, 0),
               hand_r=V(0.25, -0.10, 1.38), elb_r=V(0.5, -0.4, -1), wrist_r=(0, -50, 0), wing=WB - 0.08, wwrap=0.18)
    return build("block", [(1, stance(), "io"), (3, b, "o"), (5, add(b, hip=V(-0.005, 0, 0)), "l")])


@act
def knockdown():
    """é jogada para trás em arco: cabeça para trás, cambaleia, senta e cai de costas, quica e fica deitada."""
    st = stance()
    hit = stance(hip=V(-0.08, 0, 0.90), pel=(6, -12, 0), chest=(8, -30, 0), head=(4, -40, 0),
                 hand_l=V(0.12, 0.34, 1.52), elb_l=V(-0.6, 0.5, -0.4), hand_r=V(0.0, -0.36, 1.42), elb_r=V(-0.6, -0.5, -0.4),
                 grip_l="claw", grip_r="claw", wing=WB + 0.20)
    stag = stance(hip=V(-0.20, 0, 0.76), pel=(4, -22, 0), chest=(6, -40, 0), head=(4, -30, 0),
                  hand_l=V(-0.20, 0.40, 1.30), elb_l=V(-0.4, 0.5, -0.6), hand_r=V(-0.18, -0.42, 1.22), elb_r=V(-0.4, -0.5, -0.6),
                  foot_r=V(0.22, -0.16, 0.30), knee_r=V(1, -0.2, 0.5), foot_l=V(-0.32, 0.16, 0.10),
                  grip_l="claw", grip_r="claw", wing=WB + 0.25)
    sit = dict(hip=V(-0.26, 0, 0.28), pel=(4, -34, 0, 8), chest=(6, -52, 0, 10), head=(4, -24, 0, 10),
               hand_l=V(-0.66, 0.34, 0.50), elb_l=V(-0.2, 0.5, -0.4), hand_r=V(-0.60, -0.38, 0.46), elb_r=V(-0.2, -0.5, -0.4),
               foot_l=V(0.26, 0.16, 0.20), knee_l=V(0.3, 0.1, 1), toe_l=V(0.7, 0.2, 0.2),
               foot_r=V(0.32, -0.18, 0.30), knee_r=V(0.3, -0.1, 1), toe_r=V(0.75, -0.1, 0.2),
               grip_l="claw", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wing=WB + 0.15, wfollow=0.8)
    slam = lying_pose(hip=V(-0.30, 0, 0.18), foot_l=V(0.44, 0.14, 0.50), foot_r=V(0.38, -0.18, 0.62),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -60, 0, 30),
                      hand_l=V(-0.80, 0.40, 0.30), hand_r=V(-0.64, -0.45, 0.32), wing=0.38)
    bounce = lying_pose(hip=V(-0.29, 0, 0.21), pel=(0, -78, 0, 18), chest=(0, -74, 0, 22), head=(0, -52, 0, 26),
                        foot_l=V(0.54, 0.14, 0.24), foot_r=V(0.48, -0.18, 0.32), wing=0.34)
    lie = lying_pose()
    return build("knockdown", [(1, st, "o"), (3, hit, "io"), (6, add(hit, hip=V(-0.05, 0, -0.03)), "io"), (9, stag, "i"),
                               (13, sit, "i"), (16, slam, "o"), (19, bounce, "io"), (23, lie, "io"), (31, lie, "l")])


@act
def getup():
    """levanta em 4 desenhos: senta, ajoelha com as asas abrindo, sobe e volta à guarda (continua do knockdown)."""
    lie = lying_pose()
    sit = dict(lie, hip=V(-0.34, 0, 0.24), pel=(4, -48, 0, 10), chest=(6, -30, 0, 12), head=(6, -8, 0, 8),
               hand_l=V(-0.66, 0.30, 0.10), elb_l=V(-0.6, 0.4, 0.2), hand_r=V(-0.62, -0.32, 0.10), elb_r=V(-0.6, -0.4, 0.2),
               foot_l=V(0.20, 0.16, 0.10), knee_l=V(0.4, 0.1, 1), toe_l=V(0.85, 0.2, -0.3),
               foot_r=V(0.12, -0.18, 0.10), knee_r=V(0.4, -0.1, 1), toe_r=V(0.85, -0.1, -0.3), grip_l="open", grip_r="open",
               wing=0.45)
    kneel = crouch_pose(hip=V(-0.26, 0, 0.48), foot_l=V(-0.44, 0.16, 0.10), foot_r=V(-0.08, -0.16, 0.10),
                        hand_l=V(0.0, 0.26, 0.70), hand_r=V(-0.04, -0.26, 0.62), wing=0.62, wfollow=0.7)
    rise = stance(hip=V(-0.22, 0, 0.94), pel=(6, -2, 0), chest=(12, -6, 0), head=(4, -8, 0),
                  foot_l=V(-0.46, 0.14, 0.14), foot_r=V(-0.02, -0.13, 0.15),
                  hand_l=V(0.12, 0.30, 1.46), elb_l=V(-0.3, 0.6, -0.5), hand_r=V(-0.06, -0.30, 1.36), elb_r=V(-0.3, -0.6, -0.5),
                  wing=0.55)
    end = shift(stance(), -0.22)
    return build("getup", [(1, lie, "io"), (5, sit, "io"), (11, kneel, "io"), (17, rise, "o"), (22, mix_p(rise, end, 0.7), "io"),
                           (27, end, "io")], origem_de="knockdown")


@act
def victory():
    """pose forte: junta as mãos no peito e abre de uma vez braços e asas por inteiro, uma mão erguida, e paira."""
    st = stance()
    gather = stance(hip=V(-0.03, 0, 0.84), pel=(8, 10, 0), chest=(14, 18, 0), head=(6, 18, 0),
                    hand_l=V(0.18, 0.04, 1.22), hand_r=V(0.16, -0.08, 1.16), elb_l=V(-0.3, 0.6, -1), elb_r=V(-0.3, -0.6, -1),
                    wrist_l=(0, -40, 0), wrist_r=(0, -40, 0), wing=WB - 0.1, wwrap=0.20)
    open_ = stance(hip=V(0.0, 0, 1.04), pel=(8, -2, 0), chest=(14, -10, 0), head=(6, -16, 0),
                   hand_l=V(0.14, 0.24, 1.86), elb_l=V(-0.5, 0.6, -0.2), ext_l=0.999,
                   hand_r=V(0.30, -0.42, 1.38), elb_r=V(-0.3, -0.6, -0.4),
                   grip_l="fan", grip_r="fan",
                   foot_l=V(-0.12, 0.10, 0.20), toe_l=V(0.25, 0.05, -0.97), knee_l=V(1, 0.1, 0.2),
                   foot_r=V(0.06, -0.10, 0.26), toe_r=V(0.25, -0.05, -0.97), knee_r=V(1, -0.1, 0.3), wing=1.02)
    N0, N = 20, 44
    def hover(f, P):
        if f <= N0: return P
        t = 2 * math.pi * (f - N0) / 24.0
        P = add(P, hip=V(0, 0, 0.025 * math.sin(t)), hand_l=V(0, 0, 0.02 * math.sin(t + 0.6)), hand_r=V(0, 0, 0.02 * math.sin(t + 0.9)))
        P["wing"] = P["wing"] - 0.08 * (0.5 + 0.5 * math.cos(t))
        return P
    return build("victory", [(1, st, "io"), (7, gather, "io"), (N0, open_, "o"), (N, open_, "l")], offset=hover, chao="livre")


@act
def intro():
    """surge envolta nas asas (casulo), ergue-se, desdobra as asas e assume a guarda."""
    coc = crouch_pose(hip=V(0.0, 0, 0.62), pel=(6, 20, 0), chest=(12, 34, 0), head=(4, 30, 0),
                      hand_l=V(0.14, 0.08, 1.08), hand_r=V(0.12, -0.10, 1.02), elb_l=V(0, 0.4, -1), elb_r=V(0, -0.4, -1),
                      foot_l=V(-0.12, 0.14, 0.11), foot_r=V(0.10, -0.13, 0.11), wing=0.0, wwrap=0.80)
    stand = stance(hip=V(0.0, 0, 0.92), pel=(6, 2, 0), chest=(12, 14, 0), head=(4, 18, 0),
                   hand_l=V(0.16, 0.08, 1.30), hand_r=V(0.14, -0.10, 1.26), elb_l=V(0, 0.4, -1), elb_r=V(0, -0.4, -1),
                   foot_l=V(-0.16, 0.14, 0.115), foot_r=V(0.14, -0.13, 0.125), wing=0.15, wwrap=0.55)
    unf = stance(hip=V(0.0, 0, 0.97), pel=(6, -4, 0), chest=(14, -10, 0), head=(6, -14, 0),
                 hand_l=V(0.30, 0.40, 1.42), elb_l=V(-0.3, 0.6, -0.5), hand_r=V(0.22, -0.42, 1.36), elb_r=V(-0.3, -0.6, -0.5),
                 grip_l="fan", grip_r="fan", foot_l=V(-0.18, 0.14, 0.14), foot_r=V(0.16, -0.13, 0.15), wing=1.0, wwrap=0.0)
    return build("intro", [(1, coc, "l"), (4, coc, "io"), (11, stand, "io"), (18, unf, "o"), (22, unf, "l"),
                           (28, stance(wing=WB + 0.15), "io"), (33, stance(), "io")])


# ============================================================ agachada
@act
def crouch():
    base = crouch_pose()
    def breath(f, P):
        s = math.sin(2 * math.pi * (f - 1) / 16)
        P = add(P, hip=V(0, 0, 0.008 * s), chest=(0, 1.5 * s, 0), hand_l=V(0, 0, 0.012 * s), hand_r=V(0, 0, 0.010 * s))
        P["wing"] = WB - 0.04 + 0.04 * s
        return P
    return build("crouch", [(1, base, "l"), (17, base, "l")], loop=True, offset=breath)


@act
def crouch_down():
    return build("crouch_down", [(1, stance(), "io"), (3, mix_p(stance(), crouch_pose(), 0.55), "o"), (5, crouch_pose(), "io")])


@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.09, 0, 0.48), pel=(6, 18, 0), chest=(12, 22, 0), head=(4, 14, 0),
                      hand_l=V(0.29, 0.08, 1.06), elb_l=V(0.6, 0.3, -1), wrist_l=(0, -50, 0),
                      hand_r=V(0.26, -0.10, 0.94), elb_r=V(0.7, -0.4, -1), wrist_r=(0, -50, 0), wing=WB - 0.10, wwrap=0.15)
    return build("crouch_block", [(1, crouch_pose(), "io"), (3, blk, "o"), (5, add(blk, hip=V(-0.005, 0, 0)), "l")])


@act
def crouch_punch():
    """soco agachado curto com a mão da frente, na altura do peito: braço esticado inteiro, ombro entra."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.07, 0, 0.49), chest=(16, 28, 0), hand_l=V(0.28, 0.10, 0.96), elb_l=V(-0.5, 0.6, -0.8),
                      wrist_l=(0, -25, 0))
    hit = crouch_pose(hip=V(0.05, 0, 0.51), pel=(12, 20, 0), chest=(20, 18, 0), head=(6, -8, 0),
                      hand_l=V(1.05, 0.04, 1.00), elb_l=V(-0.1, 0.5, -1), ext_l=0.999, wrist_l=(0, 0, 0), clav_l=(12, 0, 0),
                      hand_r=V(0.22, -0.16, 0.92), wing=WB + 0.04)
    r1 = mix_p(hit, c, 0.5); r1["ext_l"] = 0.85
    return build("crouch_punch", [(1, c, "io"), (3, ant, "o"), (5, hit, "l"), (7, add(hit, hand_l=V(0.03, 0, 0)), "io"),
                                  (9, r1, "io"), (11, mix_p(hit, c, 0.85), "io"), (13, c, "io")])


@act
def crouch_kick():
    """rasteira: o corpo desce, as mãos apoiam no chão à frente, a perna de trás varre e fica LONGA e horizontal rente
    ao chão; recolhe e volta para o agachado."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.04, 0, 0.42), pel=(4, 32, 0), chest=(10, 40, 0), head=(4, -18, 0),
                      hand_l=V(0.42, 0.13, 0.78), elb_l=V(-0.3, 0.6, -0.6), hand_r=V(0.32, -0.22, 0.46), elb_r=V(-0.3, -0.6, -0.2),
                      foot_l=V(-0.30, 0.18, 0.10), knee_l=V(1, 0.3, 0.3), wing=WB)
    low = dict(c, hip=V(0.02, 0.0, 0.34), pel=(0, 34, -4), chest=(6, 42, -2), head=(4, -20, 0),
               foot_r=V(0.10, -0.20, 0.09), knee_r=V(1, -0.4, 0.6), toe_r=V(0.88, -0.1, -0.47),
               hand_r=V(0.36, -0.26, 0.07), elb_r=V(-0.6, -0.5, 0.3), hand_l=V(0.46, 0.12, 0.56), elb_l=V(-0.4, 0.6, -0.4),
               wing=WB + 0.08)
    early = dict(low, foot_l=V(0.08, 0.20, 0.12), knee_l=V(0.6, 0.3, 1), toe_l=V(0.6, 0.2, -0.5))
    full = dict(low, foot_l=V(1.10, 0.04, 0.09), knee_l=V(0.2, 0, 1), toe_l=V(1, 0.0, 0.05), lext_l=0.999, wing=WB + 0.18)
    back = dict(low, foot_l=V(0.40, 0.12, 0.10), knee_l=V(0.6, 0.2, 1), toe_l=V(0.8, 0.1, -0.3), wing=WB + 0.08)
    return build("crouch_kick", [(1, c, "io"), (3, ant, "io"), (5, early, "o"), (7, full, "l"),
                                 (9, add(full, foot_l=V(0.03, 0, 0)), "l"), (11, full, "io"), (13, back, "io"),
                                 (16, mix_p(back, c, 0.6), "io"), (19, c, "io")])


# ============================================================ no ar
@act
def jump():
    """agacha (q1), sobe esticada com as asas abertas (q2), encolhe no alto (q5-q7, q6 = mais encolhida), abre e
    desce com as pernas esticando (q9-q12) e chega de pé (q14). (Voo para a Chama usa q2, q6 e q14.)"""
    st = stance()
    sq = stance(hip=V(-0.03, 0, 0.72), pel=(6, 16, 0), chest=(10, 18, 0), head=(4, 4, 0),
                hand_l=V(0.22, 0.20, 1.00), hand_r=V(0.12, -0.22, 0.94), elb_l=V(-0.3, 0.6, -0.3), elb_r=V(-0.3, -0.6, -0.3),
                foot_l=V(-0.26, 0.14, 0.115), wing=0.52)
    take = stance(hip=V(0.0, 0, 1.04), pel=(6, -2, 0), chest=(12, -4, 0), head=(4, -8, 0),
                  foot_l=V(-0.14, 0.13, 0.15), toe_l=V(0.3, 0.1, -0.95), foot_r=V(0.06, -0.13, 0.15), toe_r=V(0.3, -0.1, -0.95),
                  knee_l=V(1, 0.1, 0.1), knee_r=V(1, -0.1, 0.1),
                  hand_l=V(0.22, 0.34, 1.62), hand_r=V(0.12, -0.36, 1.56), elb_l=V(-0.3, 0.6, -0.4), elb_r=V(-0.3, -0.6, -0.4),
                  wing=0.88)
    rise = air_pose(foot_l=V(-0.14, 0.13, 0.42), foot_r=V(0.04, -0.13, 0.38), pel=(6, 8, 0), chest=(10, 8, 0),
                    hand_l=V(0.30, 0.18, 1.44), hand_r=V(0.18, -0.20, 1.34), wing=0.74)
    tuck = air_pose(hip=V(0.0, 0, 1.02), pel=(6, 24, 0), chest=(10, 30, 0), head=(4, -6, 0),
                    foot_l=V(0.02, 0.13, 0.74), knee_l=V(1, 0.1, 0.8), foot_r=V(0.14, -0.13, 0.70), knee_r=V(1, -0.1, 0.8),
                    hand_l=V(0.34, 0.12, 1.20), hand_r=V(0.26, -0.14, 1.10), wing=0.62)
    open_ = air_pose(wing=0.64)
    fall = air_pose(foot_l=V(-0.14, 0.13, 0.36), foot_r=V(0.06, -0.13, 0.32), pel=(6, 8, 0), chest=(10, 10, 0),
                    knee_l=V(1, 0.1, 0.2), knee_r=V(1, -0.1, 0.2), hand_l=V(0.34, 0.16, 1.34), hand_r=V(0.22, -0.18, 1.22),
                    wing=0.58)
    reach = air_pose(hip=V(0.0, 0, 0.98), foot_l=V(-0.22, 0.13, 0.16), foot_r=V(0.16, -0.13, 0.14), pel=(6, 6, 0),
                     chest=(10, 8, 0), knee_l=V(1, 0.1, 0.05), knee_r=V(1, -0.1, 0.05), toe_l=V(0.4, 0.1, -0.9),
                     toe_r=V(0.4, -0.1, -0.9), hand_l=V(0.36, 0.12, 1.36), hand_r=V(0.22, -0.16, 1.22), wing=0.50)
    land = stance(hip=V(-0.01, 0, 0.88), wing=0.40)
    return build("jump", [(1, st, "io"), (3, sq, "io"), (5, take, "o"), (8, rise, "io"), (11, tuck, "io"), (13, tuck, "l"),
                          (15, add(tuck, hip=V(0, 0, -0.01), wing=0.02), "io"), (18, open_, "io"), (21, fall, "io"),
                          (25, reach, "io"), (27, mix_p(reach, land, 0.6), "io"), (29, land, "io")], chao="livre")


@act
def jump_kick():
    """voadora: recolhe o joelho, estica a perna de trás INTEIRA em diagonal para baixo, corpo compacto e asas abertas;
    segura o desenho até o chão (q4 = mergulho do Voo para a Chama)."""
    a = air_pose()
    ch = air_pose(pel=(4, 8, 0), chest=(8, 4, 0), foot_l=V(0.16, 0.10, 0.70), knee_l=V(1, 0, 0.7), toe_l=V(0.6, 0.1, -0.7),
                  hand_l=V(0.26, 0.20, 1.36), hand_r=V(0.22, -0.18, 1.26), wing=0.68)
    ext = air_pose(pel=(-6, -14, 0), chest=(0, -18, 0), head=(6, 0, 0),
                   foot_l=V(0.86, 0.04, 0.32), knee_l=V(0.4, 0, 1), toe_l=V(0.85, 0.0, -0.4), lext_l=0.999,
                   foot_r=V(-0.06, -0.13, 0.62), knee_r=V(1, -0.1, 0.6),
                   hand_l=V(0.02, 0.30, 1.30), elb_l=V(-0.4, 0.5, -0.8), hand_r=V(0.24, -0.20, 1.38), wing=0.92)
    mid = mix_p(ch, ext, 0.5); mid["lext_l"] = 0.85
    return build("jump_kick", [(1, a, "io"), (3, ch, "io"), (5, mid, "o"), (7, ext, "l"), (9, add(ext, foot_l=V(0.02, 0, -0.01)), "io"),
                               (11, add(ext, wing=-0.06), "io"), (13, add(ext, foot_l=V(0.01, 0, -0.005), wing=-0.02), "io"),
                               (15, add(ext, wing=-0.07), "io")], chao="livre")


@act
def jump_punch():
    """soco no ar: o braço da frente estica INTEIRO em diagonal para baixo, joelhos recolhidos, corpo compacto."""
    a = air_pose()
    ant = air_pose(chest=(14, 12, 0), hand_l=V(0.24, 0.12, 1.40), elb_l=V(-0.5, 0.6, -0.6), wrist_l=(0, -30, 0), wing=0.66)
    hit = air_pose(pel=(8, 18, 0), chest=(16, 22, 0), head=(6, 0, 0),
                   hand_l=V(0.98, 0.03, 1.06), elb_l=V(-0.1, 0.5, -1), ext_l=0.999, wrist_l=(0, 10, 0), clav_l=(12, 0, 0),
                   hand_r=V(0.20, -0.16, 1.24), foot_l=V(-0.06, 0.13, 0.64), wing=0.56)
    return build("jump_punch", [(1, a, "io"), (3, ant, "o"), (5, hit, "l"), (7, add(hit, hand_l=V(0.02, 0, -0.01)), "io"),
                                (9, add(hit, wing=0.04), "io"), (11, add(hit, hand_l=V(0.01, 0, 0), wing=0.0), "io")], chao="livre")


SPECIAL_LANCAR_FRAME = 15
@act
def special():
    """LUZ FALSA: junta as mãos em concha no peito (a lanterna nasce entre elas), afunda envolvendo-a com as asas e
    solta para a frente e para cima com as mãos abertas, asas abrindo; segura e volta à guarda."""
    st = stance()
    gather = stance(hip=V(-0.05, 0, 0.84), pel=(8, 10, 0), chest=(14, 16, 0), head=(6, 16, 0),
                    hand_l=V(0.24, 0.02, 1.20), elb_l=V(-0.3, 0.6, -1), hand_r=V(0.22, -0.08, 1.14), elb_r=V(-0.3, -0.6, -1),
                    wrist_l=(0, -40, 0), wrist_r=(0, -40, 0), grip_l="claw", grip_r="claw", wing=WB - 0.12, wwrap=0.25)
    deep = add(gather, hip=V(-0.02, 0, -0.03), chest=(0, 4, 0), hand_l=V(-0.02, 0, -0.04), hand_r=V(-0.02, 0, -0.04))
    burst = stance(hip=V(0.08, 0, 0.93), pel=(8, -4, 0), chest=(14, -10, 0), head=(6, -12, 0),
                   hand_l=V(0.86, 0.06, 1.56), elb_l=V(-0.2, 0.6, -0.8), ext_l=0.999, wrist_l=(0, -30, 0),
                   hand_r=V(0.76, -0.10, 1.48), elb_r=V(-0.2, -0.6, -0.8), ext_r=0.999, wrist_r=(0, -30, 0),
                   grip_l="fan", grip_r="fan", foot_r=V(0.30, -0.13, 0.125), toe_l=V(0.4, 0.12, -0.9), wing=0.95)
    hold = add(burst, hip=V(0.01, 0, 0.01), wing=-0.06)
    keys = [(1, st, "io"), (5, gather, "io"), (11, deep, "io"), (SPECIAL_LANCAR_FRAME, burst, "oo"),
            (21, hold, "l"), (27, stance(hip=V(0.04, 0, 0.88), wing=WB + 0.2), "io"), (33, st, "io")]
    a = build("special", keys)
    a["evento"] = {"lancar": (SPECIAL_LANCAR_FRAME - 1) // 2}
    return a


# ============================================================ pesos das roupas
def _vg(o, n):
    return o.vertex_groups.get(n) or o.vertex_groups.new(name=n)


def fix_petalas():
    """pétalas da saia: peso em gradiente suave bacia -> coxas (sem degrau entre pétalas vizinhas), coxa no máximo
    50% na barra, as de trás seguem menos a coxa; nada preso 100% a um osso só."""
    o = bpy.data.objects["Petalas"]; me = o.data
    names = ["pelvis", "spine_01", "thigh_l", "thigh_r"]
    G = {n: _vg(o, n) for n in names}
    keep = {G[n].index for n in names}
    others = [g for g in o.vertex_groups if g.index not in keep]
    M = o.matrix_world
    for v in me.vertices:
        co = M @ v.co
        t = _ss((0.95 - co.z) / 0.31)
        back = _ss((co.y - 0.02) / 0.14)
        wt = 0.50 * t * (1.0 - 0.55 * back)
        sl = 1.0 / (1.0 + math.exp(-co.x / 0.09))
        wl, wr = wt * sl, wt * (1 - sl)
        ws = (1 - wt) * 0.14 * (1 - t)
        wp = 1.0 - wt - ws
        for n, w in (("pelvis", wp), ("spine_01", ws), ("thigh_l", wl), ("thigh_r", wr)):
            G[n].add([v.index], max(0.0, w), "REPLACE")
    for g in others:
        g.remove([v.index for v in me.vertices])
    print("PESOS Petalas refeitos", len(me.vertices))


def smooth_weights(name, iters=8, lam=0.5):
    """suaviza os pesos (Laplaciano na malha) para tirar degraus que esticam arestas; normaliza no fim."""
    o = bpy.data.objects[name]; me = o.data; nv = len(me.vertices)
    import numpy as np
    gidx = [g.index for g in o.vertex_groups]
    W = np.zeros((nv, len(o.vertex_groups)))
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    used = W.sum(0) > 0
    E = np.array([e.vertices[:] for e in me.edges])
    deg = np.bincount(E.ravel(), minlength=nv).astype(float); deg[deg == 0] = 1
    for _ in range(iters):
        S = np.zeros_like(W)
        np.add.at(S, E[:, 0], W[E[:, 1]]); np.add.at(S, E[:, 1], W[E[:, 0]])
        W = (1 - lam) * W + lam * S / deg[:, None]
    W[:, ~used] = 0
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    for gi in np.nonzero(used)[0]:
        g = o.vertex_groups[int(gi)]
        col = W[:, gi]
        for i in range(nv):
            if col[i] > 1e-4: g.add([i], float(col[i]), "REPLACE")
            else: g.remove([i])
    print("PESOS suavizados", name, iters)


# ============================================================ principal
if __name__ == "__main__":
    import numpy as _np
    print("QOPEN graus", {s: round(math.degrees(WREST[s]["Qopen"].angle), 1) for s in "lr"})
    only = [a for a in ARGS if a in ACTS]
    if "pesos" in ARGS or not only:
        fix_petalas()
        for n in ("C_ombro0_l", "C_ombro0_r", "C_ombro1_l", "C_ombro1_r", "Penugem"):
            smooth_weights(n, iters=int(os.environ.get("V3_SMOOTH", "6")))
    names = only or list(ACTS)
    made = {n: ACTS[n]() for n in names}
    arm.animation_data.action = None
    for n in names: print("ASA", n, WLOG.get(n))
    def report(name, bone):
        a = bpy.data.actions[name]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
        n = int(a.frame_range[1]); best = (-9, 0, 0)
        sc = bpy.context.scene; sc.frame_set(1); p0 = arm.pose.bones["pelvis"].head.copy()
        for f in range(1, n + 1, 2):
            sc.frame_set(f); pb = arm.pose.bones[bone]; m = (pb.head + pb.tail) / 2
            fw = -(m.y - p0.y)
            if fw > best[0]: best = (fw, (f - 1) // 2, m.z)
        print("ALCANCE %s %s: %.2f m no quadro %d (altura %.2f)" % (name, bone, best[0], best[1], best[2]))
    for n, b in (("jab", "hand_l"), ("cross", "hand_r"), ("kick_front", "foot_l"), ("kick_round", "foot_l"),
                 ("crouch_punch", "hand_l"), ("crouch_kick", "foot_l"), ("jump_kick", "foot_l"), ("jump_punch", "hand_l"),
                 ("special", "hand_l")):
        if n in made: report(n, b)
    arm.animation_data.action = None
    bpy.ops.file.make_paths_absolute()
    out = os.environ.get("V3_OUT", DST)
    tmp = out + ".tmp.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, out)
    print("SALVO", out, [i.filepath for i in bpy.data.images])
