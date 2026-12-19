"""Quillon — as 23 ações (poses-chave à mão com IK, base: sistema de ysolde_anim_sf.py).
uso: /home/ruina/bvenv/bin/python quillon_anim.py [-- acao1 acao2 ...]   (mats.blend -> anim.blend)
Movimento mecânico: chaves com chegada seca (ease "s") e pausas travadas; chave de corda no osso extra "key".
Coordenadas: V(frente, x, z); x = +X = lado esquerdo (longe da câmera). Golpes com braço/perna ESQUERDA."""
import sys, os, math, shutil
import bpy
from mathutils import Vector, Quaternion, Matrix

sys.path.insert(0, "/home/ruina/work/scripts")
SRC = "/home/ruina/work/out/quillon/mats.blend"
BL = "/home/ruina/work/out/quillon/anim.blend"
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
bpy.ops.wm.open_mainfile(filepath=BL if (ONLY and os.path.exists(BL)) else SRC)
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


YAW_OFS = {"pel": -14.0, "chest": -18.0, "head": -10.0}   # guarda menos aberta: lê de lado, olhando para a direita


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
        elif n == "key":                                  # chave de corda: gira em torno do próprio eixo
            R = inherit @ Qax((0, 1, 0), P.get("key", 0.0))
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


EASE = {"s": lambda t: 1 - (1 - t) ** 4, "h": lambda t: 0.0 if t < 1 else 1.0,
        "io": lambda t: t * t * (3 - 2 * t), "o": lambda t: 1 - (1 - t) ** 2, "oo": lambda t: 1 - (1 - t) ** 3,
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



# ============================================================ QUILLON: poses-base (esgrimista mecânico)
# Guarda "en garde": tronco aberto para a câmera (yaw+), mão ESQUERDA (longe da câmera) à frente como lâmina,
# mão direita erguida atrás em arco, pé esquerdo à frente apontando para a frente, pé direito atrás virado para fora.
def guard(**kw):
    P = dict(hip=V(0.0, 0.0, 0.895), pel=(34, 2, 0), chest=(52, 2, -2), head=(14, -6, 0),
             hand_l=V(0.48, 0.08, 1.30), elb_l=V(-0.2, 0.4, -1), grip_l="open", wrist_l=(0, -12, 0),
             hand_r=V(-0.24, 0.02, 1.02), elb_r=V(-0.6, -0.8, 0.0), grip_r="fist", wrist_r=(0, 0, 0),
             foot_l=V(0.30, 0.10, 0.08), knee_l=V(1, 0.15, 0), toe_l=V(0.88, 0.05, -0.47),
             foot_r=V(-0.27, -0.10, 0.08), knee_r=V(0.6, -0.8, 0), toe_r=V(0.35, -0.80, -0.47),
             clav_l=(0, 0, 0), clav_r=(0, 0, 0), key=0.0)
    P.update(kw); return P


def crouch_pose(**kw):
    P = dict(hip=V(-0.02, 0.0, 0.52), pel=(34, 14, 0), chest=(50, 14, -2), head=(14, -12, 0),
             hand_l=V(0.46, 0.10, 0.96), elb_l=V(-0.2, 0.4, -1), grip_l="open", wrist_l=(0, -10, 0),
             hand_r=V(-0.20, 0.0, 0.66), elb_r=V(-0.6, -0.8, 0.0), grip_r="fist", wrist_r=(0, 0, 0),
             foot_l=V(0.30, 0.14, 0.08), knee_l=V(1, 0.25, 0.4), toe_l=V(0.88, 0.05, -0.47),
             foot_r=V(-0.26, -0.14, 0.08), knee_r=V(0.6, -0.8, 0.3), toe_r=V(0.35, -0.80, -0.47),
             clav_l=(0, 0, 0), clav_r=(0, 0, 0), key=0.0)
    P.update(kw); return P


def air_pose(**kw):
    """encolhido e simétrico como um boneco de mola (bacia na altura de pé; o jogo move o corpo)."""
    P = dict(hip=V(0.0, 0.0, 1.00), pel=(30, 14, 0), chest=(46, 18, 0), head=(14, -12, 0),
             hand_l=V(0.30, 0.16, 1.24), elb_l=V(-0.2, 0.4, -1), grip_l="open",
             hand_r=V(0.10, -0.26, 1.30), elb_r=V(-0.4, -0.6, -0.6), grip_r="open",
             foot_l=V(0.02, 0.12, 0.66), knee_l=V(1, 0.1, 0.6), toe_l=V(0.3, 0.05, -0.95),
             foot_r=V(-0.10, -0.12, 0.70), knee_r=V(1, -0.2, 0.6), toe_r=V(0.2, -0.1, -0.98),
             clav_l=(0, 0, 0), clav_r=(0, 0, 0), key=0.0)
    P.update(kw); return P


def lying_pose(**kw):
    """deitado de costas, rígido como estátua tombada, peito um pouco virado para a câmera."""
    P = dict(hip=V(-0.06, 0.0, 0.17), pel=(0, -86, 0, 36), chest=(0, -88, 0, 42), head=(0, -76, 0, 40),
             hand_l=V(-0.40, 0.40, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.25, -0.46, 0.10), elb_r=V(0, -0.6, -0.4),
             foot_l=V(0.84, 0.13, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.25, 0.9),
             foot_r=V(0.80, -0.16, 0.12), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_l="open", grip_r="open", clav_l=(0, 0, 0), clav_r=(0, 0, 0), key=0.0)
    P.update(kw); return P


def shift(P, df, hip_only=False, hip_f=None):
    P = dict(P)
    if hip_f is not None:
        P["hip"] = V(hip_f, P["hip"].x, P["hip"].z)
    for k in (("hip",) if hip_only else ("hip", "hand_l", "hand_r", "foot_l", "foot_r")):
        P[k] = P[k] + V(df, 0, 0)
    return P


def keyspin(deg_per_frame, start=0.0):
    """chave girando em passos (catraca): avança a cada 2 quadros da action (1 quadro do sprite)."""
    def fn(f, P):
        P = dict(P); P["key"] = P.get("key", 0.0) + start + deg_per_frame * 2 * ((f - 1) // 2); return P
    return fn


def chain(*fns):
    def fn(f, P):
        for g in fns: P = g(f, P)
        return P
    return fn


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


def tag(a, **props):
    for k, v in props.items(): a[k] = v
    return a


# ============================================================ ações
@act
def idle():
    """tique-taque: dois estados travados alternando com pausa seca; a chave gira em catraca."""
    g0 = guard()
    g1 = guard(hip=V(0.0, 0, 0.880), chest=(52, 5, -2), head=(16, -2, 0), hand_l=V(0.49, 0.10, 1.27),
               wrist_l=(0, -4, 0))
    keys = [(1, g0, "l"), (6, g0, "l"), (8, g1, "s"), (13, g1, "l"), (15, g0, "s"), (25, g0, "l")]
    keys = [(1, g0, "l"), (5, g0, "l"), (7, g1, "s"), (17, g1, "l"), (19, g0, "s"), (25, g0, "l")]
    return build("idle", keys, loop=True, offset=keyspin(15.0))


def gait(name, D, back=False):
    """passo de esgrima em catraca, no lugar: pé apoiado desliza para trás (frente) na velocidade da caminhada,
    pé no ar avança/recua com pausa seca. D = metros por ciclo."""
    N = 24
    base = guard()
    fL, fR = base["foot_l"], base["foot_r"]
    def track(u, b, s0, sl):
        p = 1 - sl
        uu = (u - s0) % 1.0
        if uu < sl:                                   # no ar
            t = EASE["s"](uu / sl)
            f = -p * D / 2 + p * D * t
            z = 0.075 * math.sin(math.pi * min(1, uu / sl * 1.15))
        else:
            t = (uu - sl) / p
            f = p * D / 2 - p * D * t; z = 0.0
        if back: f = -f
        return b + V(f, 0, z), z
    def fn(f, P):
        u = (f - 1) / N
        P = dict(P)
        # recuo: o pé de trás sai primeiro
        sL, sR = (0.0, 0.5) if not back else (0.5, 0.0)
        P["foot_l"], zl = track(u, fL, sL, 0.30)
        P["foot_r"], zr = track(u, fR, sR, 0.30)
        dip = 0.018 * max(zl, zr) / 0.075
        P["hip"] = P["hip"] + V(0, 0, -0.012 + dip * 0.5)
        P["key"] = 15.0 * 2 * ((f - 1) // 2)
        lift = max(zl, zr) / 0.075
        P["hand_l"] = P["hand_l"] + V(0, 0, -0.01 * lift)
        P["chest"] = (P["chest"][0], P["chest"][1] + 3 * lift, P["chest"][2])
        return P
    return build(name, [(1, base, "l"), (N + 1, base, "l")], loop=True, offset=fn)


@act
def walk_fwd():
    return gait("walk_fwd", 0.80)


@act
def walk_back():
    return gait("walk_back", 0.66, back=True)


def mixp(A, B, t):
    """pose intermediária entre duas especificações completas (t=0 -> A, t=1 -> B)."""
    return {k: lerp_val(A[k], B.get(k, A[k]), t) for k in A}


@act
def jab():
    """estocada curta da mão-lâmina (esquerda, da frente): arma recuando um palmo com a bacia afundando, dispara seca
    com o pé da frente deslizando e o ombro esquerdo entrando (peito abre), braço reto na altura do rosto, trava 2
    quadros e recolhe pelo mesmo caminho; o braço de trás desce como contrapeso."""
    g = guard()
    cock = guard(hip=V(-0.02, 0, 0.885), chest=(46, 2, -2), hand_l=V(0.40, 0.10, 1.33), wrist_l=(0, -22, 0),
                 hand_r=V(-0.22, 0.02, 1.06))
    hit = guard(hip=V(0.08, 0, 0.88), pel=(42, 4, 0), chest=(66, 4, -2), head=(16, -4, 0),
                hand_l=V(1.00, 0.04, 1.38), elb_l=V(-0.1, 0.4, -1), ext_l=0.999, wrist_l=(0, 0, 0),
                clav_l=(-14, 0, 0), foot_l=V(0.40, 0.10, 0.08), hand_r=V(-0.32, 0.0, 0.96))
    lock = dict(hit, hand_l=V(1.03, 0.04, 1.38))
    back = mixp(hit, cock, 0.6); back["ext_l"] = 0.997
    # rodada "corpo normal" (17/12): chaves nos quadros ímpares (= sprites), passagem com o cotovelo dobrado,
    # mantendo as paradas secas (ease "s") do autômato
    mid = mixp(cock, hit, 0.5); mid["ext_l"] = 0.75
    return build("jab", [(1, g, "l"), (3, cock, "io"), (5, mid, "s"), (7, hit, "s"), (9, lock, "l"), (11, back, "io"),
                         (14, g, "io")])


@act
def cross():
    """estocada longa (fente) com mecânica de verdade: carrega sentando na perna de trás com quadril e ombro girando
    para trás, lâmina recolhida junto ao rosto e o braço direito subindo em arco atrás; o braço estende ANTES do pé,
    a perna de trás estica e empurra, o pé da frente avança longe, bacia avança e desce, peito abre para a câmera,
    braço direito lança para trás como contrapeso. Trava e volta em dois tempos (o pé da frente empurra de volta)."""
    g = guard()
    load = guard(hip=V(-0.06, 0, 0.86), pel=(28, 4, 0), chest=(42, 0, -2), head=(14, -4, 0),
                 hand_l=V(0.30, 0.12, 1.40), elb_l=V(-0.4, 0.4, -1), wrist_l=(0, -30, 0),
                 hand_r=V(-0.22, -0.22, 1.58), elb_r=V(-0.6, -0.6, 0.4), grip_r="open",
                 foot_l=V(0.30, 0.10, 0.09), toe_l=V(0.88, 0.05, -0.30), knee_l=V(1, 0.15, 0.2), knee_r=V(0.6, -0.8, 0.2))
    lunge = dict(load, hip=V(0.26, 0, 0.74), pel=(46, 8, 0), chest=(70, 6, -4), head=(18, -6, 0),
                 hand_l=V(1.14, 0.02, 1.32), elb_l=V(-0.1, 0.4, -1), ext_l=0.999, wrist_l=(0, 0, 0), clav_l=(-16, 0, 0),
                 hand_r=V(-0.56, -0.30, 1.00), elb_r=V(0, -0.5, 1), ext_r=0.999,
                 foot_l=V(0.82, 0.10, 0.08), knee_l=V(1, 0.1, 0), toe_l=V(0.88, 0.05, -0.47),
                 foot_r=V(-0.30, -0.12, 0.08), knee_r=V(0.4, -0.8, 0.2), lext_r=0.995, toe_r=V(0.35, -0.80, -0.47))
    mid = dict(lunge, hip=V(0.10, 0, 0.84), pel=(40, 6, 0), chest=(62, 4, -3), foot_l=V(0.54, 0.10, 0.20),
               toe_l=V(0.88, 0.05, -0.20), hand_l=V(0.92, 0.05, 1.36), hand_r=V(-0.44, -0.30, 1.30), lext_r=0.997)
    lock = dict(lunge, hand_l=V(1.17, 0.02, 1.31))
    r1 = dict(mixp(lunge, load, 0.45), foot_l=V(0.52, 0.10, 0.15), ext_l=0.997, ext_r=0.997, lext_r=0.997)
    r2 = mixp(g, r1, 0.25)
    mid["ext_l"] = 0.75
    return build("cross", [(1, g, "l"), (3, mixp(g, load, 0.5), "io"), (5, load, "io"), (7, mid, "o"), (9, lunge, "s"), (12, lock, "l"),
                           (16, r1, "io"), (19, r2, "io"), (22, g, "io")])


@act
def kick_front():
    """chute de pistão (chassé de savate): o pé de trás salta para junto do da frente levando o peso, o joelho
    esquerdo sobe encolhido e travado, a perna estende reta como um êmbolo com o tronco tombando para trás e o braço
    direito equilibrando atrás; trava, recolhe à câmara e só então pousa."""
    g = guard()
    step = guard(hip=V(0.02, 0, 0.91), pel=(32, 0, 0), chest=(48, 0, -2),
                 foot_r=V(-0.10, -0.10, 0.12), toe_r=V(0.45, -0.75, -0.47), knee_r=V(0.7, -0.7, 0.2))
    chamber = guard(hip=V(0.02, 0, 0.93), pel=(30, -6, 0), chest=(46, -6, -2), head=(14, -2, 0),
                    foot_r=V(-0.08, -0.10, 0.08), toe_r=V(0.45, -0.75, -0.47), knee_r=V(0.7, -0.7, 0.1),
                    foot_l=V(0.20, 0.10, 0.56), knee_l=V(1, 0.1, 0.7), toe_l=V(0.5, 0.05, -0.85),
                    hand_l=V(0.42, 0.14, 1.36), hand_r=V(-0.30, -0.10, 1.10))
    ext = dict(chamber, hip=V(0.07, 0, 0.93), pel=(30, -18, 0), chest=(46, -16, -2), head=(14, 2, 0),
               foot_l=V(1.02, 0.06, 0.98), knee_l=V(0.3, 0, 1), toe_l=V(0.3, 0.0, 0.95), lext_l=0.999,
               hand_l=V(0.36, 0.20, 1.24), hand_r=V(-0.42, -0.20, 1.18))
    lock = dict(ext, foot_l=V(1.05, 0.06, 0.99))
    land = guard(hip=V(0.01, 0, 0.89), foot_l=V(0.34, 0.10, 0.10), foot_r=V(-0.16, -0.10, 0.08))
    opening = mixp(chamber, ext, 0.5); opening["lext_l"] = 0.80
    return build("kick_front", [(1, g, "l"), (3, step, "io"), (5, chamber, "s"), (7, opening, "s"), (9, ext, "s"), (12, lock, "l"),
                                (14, opening, "io"), (16, dict(chamber, lext_l=0.997), "io"), (19, land, "io"), (22, g, "io")])


@act
def kick_round():
    """chute alto em leque com a perna da frente: afunda na perna de trás, o joelho esquerdo sobe de lado, o pé de
    apoio pivota até o calcanhar apontar para o alvo, o quadril vira e o tronco tomba para trás; a canela chicoteia
    na altura da cabeça, passa pelo alvo, trava na câmara e pousa. A mão-lâmina vai para trás."""
    g = guard()
    coil = guard(hip=V(-0.05, 0, 0.86), pel=(40, 6, 0), chest=(56, 8, -2), head=(14, -4, 0),
                 hand_r=V(-0.30, -0.30, 1.40), elb_r=V(-0.6, -0.6, 0.2), hand_l=V(0.40, 0.14, 1.36),
                 foot_l=V(0.30, 0.10, 0.10), toe_l=V(0.88, 0.05, -0.35), knee_r=V(0.6, -0.8, 0.2))
    ch = dict(coil, hip=V(-0.04, 0, 0.92), pel=(54, -8, -4), chest=(60, -10, -6), head=(16, 0, 0),
              foot_l=V(0.12, 0.34, 0.86), knee_l=V(1, -0.1, 0.6), toe_l=V(0.4, 0.3, -0.85),
              toe_r=V(0.10, -0.90, -0.47), knee_r=V(0.5, -0.9, 0.1),
              hand_l=V(0.16, 0.30, 1.30), elb_l=V(-0.4, 0.4, -0.6))
    high = dict(ch, hip=V(-0.06, 0, 0.93), pel=(64, -22, -10), chest=(66, -28, -12), head=(16, 6, 0),
                foot_l=V(0.88, 0.04, 1.50), knee_l=V(0.2, -0.6, 0.8), toe_l=V(0.8, -0.2, 0.4), lext_l=0.999,
                toe_r=V(-0.60, -0.60, -0.47), knee_r=V(0.2, -1, 0.1),
                hand_l=V(0.04, 0.36, 1.20), hand_r=V(-0.42, -0.42, 1.16), elb_r=V(0, -0.6, 0.4))
    thru = dict(high, foot_l=V(0.80, -0.16, 1.42), pel=(70, -20, -8))
    fol = dict(high, foot_l=V(0.54, -0.22, 1.12), knee_l=V(1, -0.5, 0.5), lext_l=0.997, pel=(64, -14, -6),
               chest=(64, -18, -8), toe_r=V(-0.30, -0.80, -0.47))
    rech = dict(ch, foot_l=V(0.18, 0.16, 0.80), knee_l=V(1, 0.1, 0.6), toe_r=V(0.25, -0.85, -0.47))
    land = guard(hip=V(-0.01, 0, 0.88), foot_l=V(0.30, 0.10, 0.10))
    turn = mixp(ch, high, 0.4); turn["lext_l"] = 0.75
    whip = mixp(ch, high, 0.75); whip["lext_l"] = 0.92
    return build("kick_round", [(1, g, "l"), (3, coil, "io"), (5, mixp(coil, ch, 0.6), "o"), (7, turn, "s"), (9, whip, "s"), (11, high, "s"),
                                (13, thru, "l"),
                                (16, fol, "io"), (19, rech, "s"), (24, land, "io"), (29, g, "io")])


@act
def hit_high():
    g = guard()
    snap = guard(hip=V(-0.06, 0, 0.89), pel=(30, -6, 0), chest=(44, -18, 4), head=(8, -34, 6),
                 hand_l=V(0.30, 0.24, 1.42), elb_l=V(-0.4, 0.5, -0.6), hand_r=V(-0.30, -0.38, 1.42), grip_l="claw", grip_r="claw")
    jit = dict(snap, head=(10, -26, -4), chest=(46, -14, 2))
    return build("hit_high", [(1, g, "l"), (2, snap, "s"), (4, jit, "s"), (6, snap, "s"), (10, snap, "l"), (14, g, "s")])


@act
def hit_low():
    g = guard()
    fold = guard(hip=V(-0.08, 0, 0.84), pel=(30, 18, 0), chest=(44, 34, 0), head=(12, 14, 0),
                 hand_l=V(0.24, 0.16, 1.02), elb_l=V(-0.4, 0.5, -0.2), hand_r=V(0.02, -0.30, 1.06), elb_r=V(-0.5, -0.6, 0),
                 grip_l="claw", grip_r="claw")
    jit = dict(fold, chest=(44, 28, 4), head=(12, 8, -4))
    return build("hit_low", [(1, g, "l"), (2, fold, "s"), (4, jit, "s"), (6, fold, "s"), (10, fold, "l"), (14, g, "s")])


@act
def block():
    """parada: antebraço esquerdo vertical diante do rosto, mão direita trava o cotovelo."""
    g = guard()
    par = guard(hip=V(-0.05, 0, 0.87), pel=(36, 4, 0), chest=(58, 8, 0), head=(14, 6, 0),
                hand_l=V(0.30, 0.02, 1.56), elb_l=V(0.4, 0.4, -1), wrist_l=(0, 10, 0),
                hand_r=V(0.18, -0.10, 1.28), elb_r=V(-0.3, -0.8, -0.4))
    return build("block", [(1, g, "l"), (3, par, "s"), (7, par, "l")])


@act
def crouch():
    c0 = crouch_pose(); c1 = crouch_pose(hip=V(-0.02, 0, 0.51), hand_l=V(0.45, 0.10, 0.94), head=(16, -8, 0))
    return build("crouch", [(1, c0, "l"), (5, c0, "l"), (7, c1, "s"), (13, c1, "l"), (15, c0, "s"), (17, c0, "l")],
                 loop=True, offset=keyspin(15.0))


@act
def crouch_down():
    return build("crouch_down", [(1, guard(), "l"), (3, crouch_pose(hip=V(-0.01, 0, 0.66)), "s"), (5, crouch_pose(), "s")])


@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.06, 0, 0.50), chest=(56, 18, 0), head=(14, 10, 0),
                      hand_l=V(0.30, 0.02, 1.08), elb_l=V(0.4, 0.4, -1), hand_r=V(0.16, -0.12, 0.88), elb_r=V(-0.3, -0.8, -0.4))
    return build("crouch_block", [(1, crouch_pose(), "l"), (3, blk, "s"), (6, blk, "l")])


@act
def crouch_punch():
    c = crouch_pose()
    ant = crouch_pose(hand_l=V(0.32, 0.12, 0.98), chest=(56, 12, -2))
    hit = crouch_pose(hip=V(0.06, 0, 0.51), pel=(40, 14, 0), chest=(64, 14, -2), head=(16, -8, 0),
                      hand_l=V(0.82, 0.02, 0.96), elb_l=V(-0.1, 0.4, -1), ext_l=0.999, wrist_l=(0, 0, 0),
                      clav_l=(-10, 0, 0), hand_r=V(-0.16, -0.32, 1.08))
    ant = mixp(ant, hit, 0.3); ant["ext_l"] = 0.8
    return build("crouch_punch", [(1, c, "l"), (3, ant, "s"), (5, hit, "s"), (9, hit, "l"), (11, ant, "s"), (13, c, "s")])


@act
def crouch_kick():
    """rasteira de compasso: apoiado na mão direita, a perna esquerda estende reta rente ao chão."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.06, 0, 0.44), pel=(38, 24, 0), chest=(52, 30, 0),
                      hand_r=V(0.02, -0.34, 0.10), elb_r=V(-0.4, -0.6, 0.3), grip_r="open",
                      foot_l=V(0.22, 0.16, 0.10), knee_l=V(1, 0.4, 0.2))
    sweep = dict(ant, hip=V(-0.04, 0, 0.36), pel=(36, 26, -4), chest=(50, 30, -2), head=(14, -14, 0),
                 foot_r=V(-0.10, -0.20, 0.08), knee_r=V(1, -0.5, 0.6),
                 hand_l=V(0.26, 0.16, 0.74), elb_l=V(-0.2, 0.4, -1))
    mid = dict(sweep, foot_l=V(0.58, 0.32, 0.10), toe_l=V(0.6, 0.6, -0.1), knee_l=V(0.3, 0.6, 1))
    full = dict(sweep, foot_l=V(1.02, 0.08, 0.09), toe_l=V(1, 0.05, 0.08), knee_l=V(0, 0.2, 1), lext_l=0.999)
    return build("crouch_kick", [(1, c, "l"), (3, ant, "s"), (5, mid, "o"), (7, full, "s"), (12, full, "l"),
                                 (15, dict(mid, foot_l=V(0.45, 0.25, 0.10)), "s"), (19, c, "s")])


@act
def jump():
    g = guard()
    sq = guard(hip=V(-0.02, 0, 0.74), pel=(32, 12, 0), chest=(48, 12, 0), head=(14, 0, 0),
               hand_l=V(0.30, 0.16, 1.02), hand_r=V(0.00, -0.30, 1.00), elb_r=V(-0.5, -0.6, 0),
               foot_l=V(0.22, 0.10, 0.08), foot_r=V(-0.20, -0.10, 0.08))
    take = guard(hip=V(0.0, 0, 1.04), pel=(32, 0, 0), chest=(50, 0, 0), head=(14, -6, 0),
                 foot_l=V(0.06, 0.12, 0.14), toe_l=V(0.4, 0.1, -0.9), foot_r=V(-0.08, -0.12, 0.14), toe_r=V(0.3, -0.2, -0.9),
                 knee_r=V(1, -0.2, 0), hand_l=V(0.34, 0.16, 1.56), hand_r=V(0.10, -0.30, 1.62))
    top = air_pose()
    fall = air_pose(foot_l=V(0.06, 0.12, 0.34), foot_r=V(-0.06, -0.12, 0.32), pel=(30, 6, 0), chest=(46, 8, 0),
                    knee_l=V(1, 0.1, 0.1), knee_r=V(1, -0.1, 0.1), hand_l=V(0.40, 0.18, 1.34), hand_r=V(-0.10, -0.32, 1.40))
    land = guard(hip=V(0.0, 0, 0.98), foot_l=V(0.20, 0.10, 0.10), foot_r=V(-0.16, -0.10, 0.10), toe_l=V(0.6, 0.05, -0.8),
                 toe_r=V(0.35, -0.6, -0.7))
    return build("jump", [(1, g, "l"), (3, sq, "s"), (5, take, "s"), (9, top, "s"), (19, top, "l"),
                          (23, fall, "io"), (27, land, "io")], offset=keyspin(30.0))


@act
def jump_kick():
    a = air_pose()
    ch = air_pose(foot_l=V(0.16, 0.12, 0.66), knee_l=V(1, 0, 0.6), toe_l=V(0.6, 0.1, -0.7),
                  hand_l=V(0.16, 0.24, 1.34), hand_r=V(-0.10, -0.30, 1.40))
    ext = air_pose(pel=(36, -6, 0), chest=(52, -10, 0), head=(16, -4, 0),
                   foot_l=V(0.82, 0.06, 0.46), knee_l=V(0.4, 0, 1), toe_l=V(0.8, 0.0, -0.4), lext_l=0.999,
                   foot_r=V(-0.08, -0.14, 0.62), knee_r=V(1, -0.1, 0.5),
                   hand_l=V(0.10, 0.30, 1.30), hand_r=V(-0.30, -0.32, 1.46), elb_r=V(-0.4, -0.6, -0.2))
    meio = mixp(ch, ext, 0.5); meio["lext_l"] = 0.8
    return build("jump_kick", [(1, a, "l"), (3, ch, "s"), (5, meio, "s"), (7, ext, "s"), (15, ext, "l")])


@act
def jump_punch():
    a = air_pose()
    ant = air_pose(chest=(50, 18, 0), hand_l=V(0.18, 0.20, 1.38))
    hit = air_pose(pel=(36, 22, 0), chest=(58, 30, 0), head=(16, 4, 0),
                   hand_l=V(0.78, 0.04, 0.96), elb_l=V(-0.1, 0.4, -1), ext_l=0.999, clav_l=(-10, 0, 0),
                   hand_r=V(-0.20, -0.30, 1.40))
    ant = mixp(ant, hit, 0.4); ant["ext_l"] = 0.8
    return build("jump_punch", [(1, a, "l"), (3, ant, "s"), (5, hit, "s"), (11, hit, "l")])


LANCAR_SRC = 15          # frame da action (30 fps) em que a engrenagem sai do peito
@act
def special():
    """ENGRENAGEM SALTITANTE: fecha-se (braços cruzados diante do peito, chave gira rápido), abre os braços de
    uma vez para trás e empurra o peito: a janela dispara a engrenagem. Pausa seca e volta à guarda."""
    g = guard()
    close = guard(hip=V(-0.06, 0, 0.86), pel=(36, 8, 0), chest=(54, 18, 0), head=(14, 10, 0),
                  hand_l=V(0.20, -0.06, 1.24), elb_l=V(0.3, 0.6, -1), hand_r=V(0.22, 0.06, 1.30), elb_r=V(0.3, -0.7, -1),
                  grip_l="fist", grip_r="fist", foot_l=V(0.28, 0.10, 0.08))
    tight = dict(close, chest=(54, 24, 0), head=(14, 16, 0), hip=V(-0.08, 0, 0.84))
    fire = guard(hip=V(0.06, 0, 0.88), pel=(40, -4, 0), chest=(66, -14, 0), head=(16, -6, 0),
                 hand_l=V(-0.14, 0.44, 1.30), elb_l=V(0, 0.6, -0.4), ext_l=0.99, grip_l="open", wrist_l=(0, 0, 0),
                 hand_r=V(-0.34, -0.42, 1.30), elb_r=V(0, -0.6, -0.4), ext_r=0.99, grip_r="open",
                 foot_l=V(0.34, 0.10, 0.08), foot_r=V(-0.30, -0.10, 0.08))
    recoil = dict(fire, hip=V(0.0, 0, 0.885), chest=(64, -8, 0))
    keys = [(1, g, "l"), (5, close, "s"), (11, tight, "l"), (LANCAR_SRC, fire, "s"), (17, recoil, "s"),
            (23, recoil, "l"), (27, guard(hand_l=V(0.40, 0.12, 1.30)), "s"), (31, g, "s")]
    def spin(f, P):
        P = dict(P)
        # dá corda rápido enquanto se fecha; trava no disparo
        P["key"] = 45.0 * 2 * ((min(f, LANCAR_SRC) - 1) // 2)
        return P
    a = build("special", keys, offset=spin)
    a["evento"] = {"lancar": (LANCAR_SRC - 1) // 2}
    return a


@act
def knockdown():
    """tomba rígido para trás como estátua: joelhos travam, cai em bloco, quica e para."""
    g = guard()
    hit = guard(hip=V(-0.06, 0, 0.90), pel=(30, -10, 0), chest=(44, -26, 0), head=(10, -36, 0),
                hand_l=V(0.10, 0.40, 1.50), elb_l=V(-0.6, 0.5, -0.4), hand_r=V(-0.10, -0.45, 1.46), elb_r=V(-0.6, -0.5, -0.4),
                grip_l="claw", grip_r="claw")
    lock = dict(hit, hip=V(-0.10, 0, 0.93), pel=(28, -16, 0), chest=(36, -24, 0), head=(10, -26, 0),
                foot_l=V(0.12, 0.10, 0.08), foot_r=V(-0.08, -0.12, 0.08), knee_l=V(1, 0, 0), knee_r=V(1, 0, 0),
                hand_l=V(-0.10, 0.36, 1.10), hand_r=V(-0.12, -0.36, 1.10), elb_l=V(0, 0.6, -0.2), elb_r=V(0, -0.6, -0.2))
    tilt = dict(lock, hip=V(-0.30, 0, 0.74), pel=(20, -40, 0, 6), chest=(24, -46, 0, 8), head=(10, -44, 0, 8),
                foot_l=V(0.26, 0.10, 0.12), foot_r=V(0.14, -0.12, 0.14), hand_l=V(-0.40, 0.38, 0.96), hand_r=V(-0.40, -0.38, 0.96))
    slam = lying_pose(hip=V(-0.08, 0, 0.17), foot_l=V(0.82, 0.13, 0.30), foot_r=V(0.78, -0.16, 0.36),
                      toe_l=V(0.4, 0.2, 0.9), toe_r=V(0.4, -0.2, 0.9), hand_l=V(-0.40, 0.46, 0.26), hand_r=V(-0.26, -0.50, 0.28))
    bounce = lying_pose(hip=V(-0.07, 0, 0.23), pel=(0, -80, 0, 34), chest=(0, -80, 0, 40), head=(0, -64, 0, 38),
                        foot_l=V(0.82, 0.13, 0.20), foot_r=V(0.78, -0.16, 0.24))
    lie = lying_pose()
    return build("knockdown", [(1, hit, "s"), (4, lock, "s"), (8, tilt, "i"), (12, slam, "i"), (16, bounce, "o"),
                               (20, lie, "i"), (23, dict(lie, head=(0, -80, 0, 40)), "s"), (31, lie, "l")])


@act
def getup():
    """levanta por etapas travadas: tronco ergue duro pela cintura, recolhe as pernas, sobe em dois estalos."""
    lie = lying_pose()
    sit = dict(hip=V(-0.12, 0, 0.19), pel=(20, -30, 0, 10), chest=(30, -6, 0, 10), head=(14, -4, 0, 6),
               hand_l=V(-0.34, 0.34, 0.09), elb_l=V(-0.6, 0.4, 0.2), hand_r=V(-0.32, -0.38, 0.09), elb_r=V(-0.6, -0.4, 0.2),
               foot_l=V(0.70, 0.13, 0.09), knee_l=V(0, 0, 1), toe_l=V(0.6, 0.1, 0.6),
               foot_r=V(0.64, -0.16, 0.09), knee_r=V(0, -0.1, 1), toe_r=V(0.6, -0.1, 0.6),
               grip_l="open", grip_r="open", clav_l=(0, 0, 0), clav_r=(0, 0, 0), key=0.0)
    tuck = dict(sit, hip=V(-0.06, 0, 0.36), pel=(30, 12, 0), chest=(44, 30, 0), head=(16, 2, 0),
                foot_l=V(0.12, 0.14, 0.08), foot_r=V(-0.02, -0.16, 0.08), knee_l=V(1, 0.3, 0.6), knee_r=V(1, -0.3, 0.6),
                toe_l=V(0.88, 0.05, -0.47), toe_r=V(0.5, -0.6, -0.47),
                hand_l=V(0.14, 0.26, 0.08), elb_l=V(-0.2, 0.5, 0.2), hand_r=V(0.18, -0.34, 0.08), elb_r=V(-0.2, -0.5, 0.2))
    squat = crouch_pose(hip=V(-0.02, 0, 0.54))
    dx = -0.06
    tuck, squat = shift(tuck, 0.0), shift(squat, dx)
    return build("getup", [(1, lie, "l"), (4, lie, "l"), (7, sit, "s"), (11, sit, "l"), (15, tuck, "s"), (19, squat, "s"),
                           (23, shift(guard(hip=V(0.0, 0, 0.84)), dx), "s"), (27, shift(guard(), dx), "s")],
                 offset=keyspin(-30.0))


@act
def victory():
    """reverência mecânica: mão direita ao peito, curva-se em três estalos, a chave gira solta."""
    g = guard()
    stand = guard(hip=V(0.0, 0, 0.94), pel=(40, 0, 0), chest=(56, -2, 0), head=(16, -8, 0),
                  hand_l=V(0.22, 0.30, 0.98), elb_l=V(-0.3, 0.6, 0), grip_l="open",
                  hand_r=V(0.16, 0.04, 1.32), elb_r=V(0.2, -0.8, -0.6), grip_r="open",
                  foot_l=V(0.16, 0.12, 0.08), foot_r=V(-0.10, -0.12, 0.08), knee_l=V(1, 0.1, 0), knee_r=V(0.6, -0.8, 0),
                  toe_l=V(0.88, 0.1, -0.47), toe_r=V(0.4, -0.8, -0.47))
    flourish = dict(stand, hand_l=V(0.40, 0.46, 1.36), elb_l=V(0, 0.6, -0.6), grip_l="open")
    b1 = dict(stand, pel=(40, 14, 0), chest=(56, 22, 0), head=(16, 18, 0), hip=V(-0.04, 0, 0.93),
              hand_l=V(0.20, 0.52, 1.06), elb_l=V(0, 0.6, -0.4))
    b2 = dict(b1, pel=(40, 26, 0), chest=(56, 44, 0), head=(16, 40, 0), hip=V(-0.08, 0, 0.91),
              hand_l=V(-0.04, 0.56, 0.98))
    up = dict(stand, head=(16, -12, 0))
    keys = [(1, g, "l"), (5, stand, "s"), (9, flourish, "s"), (13, flourish, "l"), (16, b1, "s"), (19, b1, "l"),
            (22, b2, "s"), (32, b2, "l"), (36, up, "s"), (46, up, "l")]
    return build("victory", keys, offset=keyspin(30.0))


@act
def intro():
    """a chave dá corda (catraca), depois ele 'liga' travando cada junta: cabeça, braço direito, esquerdo, pernas."""
    slump = guard(hip=V(-0.02, 0, 0.90), pel=(30, 10, 0), chest=(40, 34, 0), head=(10, 52, 0),
                  hand_l=V(0.08, 0.22, 0.86), elb_l=V(-0.6, 0.4, 0), grip_l="claw",
                  hand_r=V(0.00, -0.26, 0.84), elb_r=V(-0.6, -0.4, 0), grip_r="claw",
                  foot_l=V(0.12, 0.12, 0.08), foot_r=V(-0.10, -0.12, 0.08), knee_l=V(1, 0, 0), knee_r=V(0.6, -0.6, 0),
                  toe_l=V(0.88, 0.1, -0.47), toe_r=V(0.6, -0.6, -0.47))
    s1 = dict(slump, chest=(46, 6, 0), head=(14, -6, 0))                          # tronco e cabeça travam
    s2 = dict(s1, hand_r=guard()["hand_r"], elb_r=guard()["elb_r"], grip_r="open")  # braço direito
    s3 = dict(s2, hand_l=guard()["hand_l"], elb_l=guard()["elb_l"], grip_l="open")  # braço esquerdo
    g = guard()
    keys = [(1, slump, "l"), (14, slump, "l"), (16, s1, "s"), (19, s1, "l"), (21, s2, "s"), (24, s2, "l"),
            (26, s3, "s"), (29, s3, "l"), (32, g, "s"), (36, g, "l")]
    def wind(f, P):
        P = dict(P)
        P["key"] = (60.0 * 2 * ((f - 1) // 2) if f <= 14 else 420.0) + (0 if f <= 14 else 0)
        return P
    return build("intro", keys, offset=wind)


names = ONLY or list(ACTS)
for n in names:
    ACTS[n]()
for a in bpy.data.actions:
    a.use_fake_user = True
arm.animation_data.action = bpy.data.actions["idle"]; arm.animation_data.action_slot = bpy.data.actions["idle"].slots[0]
tmp = BL + ".tmp.blend"
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
os.replace(tmp, BL)
print("ANIM OK", sorted(a.name for a in bpy.data.actions))
