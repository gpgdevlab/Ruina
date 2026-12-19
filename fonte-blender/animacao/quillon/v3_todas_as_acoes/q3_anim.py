"""Quillon — as 23 ações (poses-chave à mão com IK, base: sistema de ysolde_anim_sf.py).
uso: /home/ruina/bvenv/bin/python quillon_anim.py [-- acao1 acao2 ...]   (mats.blend -> anim.blend)
Movimento mecânico: chaves com chegada seca (ease "s") e pausas travadas; chave de corda no osso extra "key".
Coordenadas: V(frente, x, z); x = +X = lado esquerdo (longe da câmera). Golpes com braço/perna ESQUERDA."""
import sys, os, math, shutil
import bpy
from mathutils import Vector, Quaternion, Matrix

sys.path.insert(0, "/home/ruina/work/scripts")
SRC = "/root/blends6/out/quillon/anim.blend"
BL = "/root/anim3/quillon/anim_v3.blend"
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


YAW_OFS = {"pel": 0.0, "chest": 0.0, "head": 0.0}   # v3: giros já líquidos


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



# ============================================================ QUILLON v3 (18/12): poses refeitas do zero
# Lógica de movimento da referência (SF2): poucos desenhos fortes, antecipação curta, membro TODO esticado na altura
# do ombro no quadro ativo, tronco de perfil para a câmera do jogo (yaw 20°), os dois braços e as duas pernas
# separados e visíveis. Giros já líquidos (YAW_OFS = 0): peito com yaw entre -12 e +46 (nunca de frente/de costas).
# Lado perto da câmera = direito (-X). Mão da frente = hand_l (lado longe), mão de trás = hand_r (lado perto).
# Chaves escritas em desenhos do sprite: K(q) = quadro 2q+1 da action (o render amostra 1 de cada 2).

def K(q):
    return 2 * q + 1


def guard(**kw):
    """en garde de duelista: base larga (0,56 m), joelhos dobrados, pé esquerdo à frente; mão da frente alta e
    adiantada (lâmina), mão de trás à frente do esterno, do lado da câmera (sempre visível)."""
    P = dict(hip=V(0.0, 0.0, 0.880), pel=(20, 4, 0), chest=(28, 4, -2), head=(6, -6, 0),
             hand_l=V(0.44, 0.10, 1.31), elb_l=V(-0.2, 0.5, -1), grip_l="fist", wrist_l=(0, -8, 0),
             hand_r=V(0.20, -0.13, 1.17), elb_r=V(-0.2, -0.6, -1), grip_r="fist", wrist_r=(0, 0, 0),
             foot_l=V(0.30, 0.11, 0.08), knee_l=V(1, 0.12, 0), toe_l=V(0.88, 0.05, -0.47),
             foot_r=V(-0.26, -0.11, 0.08), knee_r=V(0.8, -0.5, 0), toe_r=V(0.55, -0.68, -0.47),
             clav_l=(0, 0, 0), clav_r=(0, 0, 0), key=0.0, lext_l=0.997, lext_r=0.997, ext_l=0.997, ext_r=0.997)
    P.update(kw); return P


def crouch_pose(**kw):
    """agachada de lutador: pés escalonados, peso no joelho da frente, tronco sobre ele, guarda igual à de pé."""
    P = guard(hip=V(-0.02, 0.0, 0.53), pel=(18, 14, 0), chest=(26, 16, -2), head=(6, -14, 0),
              hand_l=V(0.44, 0.10, 0.99), hand_r=V(0.22, -0.13, 0.86),
              foot_l=V(0.30, 0.13, 0.08), knee_l=V(1, 0.15, 0.6), toe_l=V(0.88, 0.05, -0.47),
              foot_r=V(-0.26, -0.13, 0.08), knee_r=V(0.8, -0.4, 0.2), toe_r=V(0.62, -0.5, -0.6))
    P.update(kw); return P


def air_pose(**kw):
    """no alto do pulo: compacto, joelhos no peito, guarda mantida (o jogo move o corpo)."""
    P = guard(hip=V(0.0, 0.0, 1.00), pel=(18, 16, 0), chest=(26, 18, -2), head=(6, -12, 0),
              hand_l=V(0.38, 0.12, 1.30), hand_r=V(0.18, -0.13, 1.18),
              foot_l=V(0.10, 0.12, 0.70), knee_l=V(1, 0.1, 0.9), toe_l=V(0.5, 0.05, -0.85),
              foot_r=V(-0.08, -0.12, 0.66), knee_r=V(1, -0.1, 0.8), toe_r=V(0.4, -0.1, -0.9))
    P.update(kw); return P


def lying_pose(**kw):
    """deitado de costas (cabeça para trás), peito um pouco virado para a câmera."""
    P = guard(hip=V(-0.10, 0.0, 0.17), pel=(0, -86, 0, 30), chest=(0, -88, 0, 34), head=(0, -78, 0, 34),
              hand_l=V(-0.42, 0.38, 0.12), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.22, -0.44, 0.12), elb_r=V(0, -0.6, -0.4),
              foot_l=V(0.80, 0.13, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.2, 0.9),
              foot_r=V(0.70, -0.14, 0.16), knee_r=V(0.1, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
              grip_l="open", grip_r="open")
    P.update(kw); return P


def mixp(A, B, t):
    return {k: lerp_val(A[k], B.get(k, A[k]), t) for k in A}


def keyspin(deg_per_frame, start=0.0):
    def fn(f, P):
        P = dict(P); P["key"] = P.get("key", 0.0) + start + deg_per_frame * 2 * ((f - 1) // 2); return P
    return fn


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


# ============================================================ guarda e deslocamento
@act
def idle():
    """balanço vivo nos joelhos (2 cm) em dois tempos, a chave dá corda em catraca."""
    g0 = guard()
    g1 = guard(hip=V(0.0, 0, 0.860), chest=(28, 6, -2), head=(6, -4, 0),
               hand_l=V(0.44, 0.10, 1.295), hand_r=V(0.20, -0.13, 1.155))
    keys = [(K(0), g0, "l"), (K(3), g1, "io"), (K(6), g0, "io"), (K(9), g1, "io"), (K(12), g0, "io")]
    return build("idle", keys, loop=True, offset=keyspin(15.0))


def gait(name, D, back=False):
    """ciclo de 6 desenhos por passo, guarda mantida, corpo de perfil; o pé no ar sobe pouco e assenta seco."""
    N = 24
    base = guard()
    fL, fR = base["foot_l"], base["foot_r"]
    def track(u, b, s0, sl):
        p = 1 - sl
        uu = (u - s0) % 1.0
        if uu < sl:
            t = EASE["io"](uu / sl)
            f = -p * D / 2 + p * D * t
            z = 0.07 * math.sin(math.pi * uu / sl)
        else:
            t = (uu - sl) / p
            f = p * D / 2 - p * D * t; z = 0.0
        if back: f = -f
        return b + V(f, 0, z), z
    def fn(f, P):
        u = (f - 1) / N + 0.18          # começa com os dois pés no lugar da guarda (troca idle<->andar sem pulo)
        P = dict(P)
        sL, sR = (0.0, 0.5) if not back else (0.5, 0.0)
        P["foot_l"], zl = track(u, fL, sL, 0.36)
        P["foot_r"], zr = track(u, fR, sR, 0.36)
        lift = max(zl, zr) / 0.07
        P["hip"] = P["hip"] + V(0, 0, -0.008 + 0.016 * lift)
        P["key"] = 15.0 * 2 * ((f - 1) // 2)
        P["hand_l"] = P["hand_l"] + V(0, 0, -0.012 * lift)
        P["hand_r"] = P["hand_r"] + V(0, 0, -0.008 * lift)
        P["chest"] = (P["chest"][0], P["chest"][1] + 2 * lift, P["chest"][2])
        return P
    return build(name, [(1, base, "l"), (N + 1, base, "l")], loop=True, offset=fn)


@act
def walk_fwd():
    return gait("walk_fwd", 0.70)


@act
def walk_back():
    return gait("walk_back", 0.58, back=True)


# ============================================================ socos
@act
def jab():
    """soco fraco com a mão da frente: recua um palmo (1 desenho), dispara com o ombro e a bacia entrando, braço
    todo esticado na altura do ombro, estalo de 3 cm e volta em dois tempos. O pé da frente desliza."""
    g = guard()
    ant = guard(hip=V(-0.02, 0, 0.875), chest=(24, 4, -2), hand_l=V(0.36, 0.10, 1.33), wrist_l=(0, -16, 0))
    mid = guard(hip=V(0.03, 0, 0.872), pel=(24, 5, 0), chest=(36, 5, -2), head=(8, -5, 0),
                hand_l=V(0.66, 0.07, 1.37), ext_l=0.85, foot_l=V(0.34, 0.11, 0.08), clav_l=(6, 0, 0),
                hand_r=V(0.18, -0.13, 1.20))
    hit = guard(hip=V(0.07, 0, 0.868), pel=(28, 6, 0), chest=(44, 6, -2), head=(10, -5, 0),
                hand_l=V(1.10, 0.03, 1.39), elb_l=V(-0.2, 0.3, -1), ext_l=0.999, wrist_l=(0, 0, 0),
                clav_l=(12, 0, 0), foot_l=V(0.38, 0.11, 0.08), hand_r=V(0.16, -0.13, 1.22))
    snap = dict(hit, hip=V(0.08, 0, 0.866), chest=(46, 7, -2), clav_l=(14, 0, 0))
    back = mixp(hit, g, 0.55); back["ext_l"] = 0.95
    return build("jab", [(K(0), g, "l"), (K(1), ant, "io"), (K(2), mid, "s"), (K(3), hit, "s"), (K(4), snap, "l"),
                         (K(5), back, "io"), (K(6), g, "io")], nframes=K(6))


@act
def cross():
    """direto (soco forte) com a mão de TRÁS (hand_r, do lado da câmera): carrega 2 desenhos sentando na perna de
    trás e girando o ombro direito para trás; o pé da frente dá um passo longo, a bacia avança e desce, o ombro
    direito entra e o braço passa à frente do corpo até esticar na altura do ombro. O pé de trás gira na ponta.
    A mão da frente recolhe à frente da barriga (legível, abaixo do braço que soca). Ativo nos desenhos 4 a 6."""
    g = guard()
    load = guard(hip=V(-0.06, 0, 0.855), pel=(26, 6, 0), chest=(40, 6, -2), head=(8, -6, 0),
                 hand_l=V(0.40, 0.11, 1.30), hand_r=V(0.06, -0.15, 1.26), elb_r=V(-0.5, -0.5, -0.8),
                 wrist_r=(0, -10, 0), knee_r=V(0.8, -0.5, 0.2))
    load2 = dict(load, hip=V(-0.08, 0, 0.845), chest=(44, 7, -2), pel=(28, 7, 0), hand_r=V(0.02, -0.16, 1.27))
    mid = guard(hip=V(0.15, 0, 0.82), pel=(16, 9, 0), chest=(18, 10, -2), head=(6, -8, 0),
                hand_r=V(0.56, -0.12, 1.32), elb_r=V(-0.3, -0.5, -1), ext_r=0.85,
                hand_l=V(0.50, 0.12, 1.18), elb_l=V(-0.3, 0.6, -1),
                foot_l=V(0.54, 0.11, 0.13), toe_l=V(0.88, 0.05, -0.3),
                foot_r=V(-0.25, -0.11, 0.08), toe_r=V(0.6, -0.5, -0.62))
    hit = guard(hip=V(0.33, 0, 0.79), pel=(10, 12, 0), chest=(6, 14, -2), head=(6, -12, 0),
                hand_r=V(1.45, -0.10, 1.28), elb_r=V(-0.2, -0.3, -1), ext_r=0.999, clav_r=(-22, 0, 0),
                hand_l=V(0.58, 0.12, 1.12), elb_l=V(-0.4, 0.6, -1),
                foot_l=V(0.72, 0.11, 0.08), knee_l=V(1, 0.1, 0.1), toe_l=V(0.88, 0.05, -0.47),
                foot_r=V(-0.22, -0.11, 0.08), toe_r=V(0.55, -0.35, -0.76), knee_r=V(0.9, -0.4, 0.1), lext_r=0.99)
    snap = dict(hit, hip=V(0.355, 0, 0.785), chest=(4, 15, -2), clav_r=(-24, 0, 0), hand_r=V(1.50, -0.10, 1.28))
    hold = dict(hit, hip=V(0.34, 0, 0.79), ext_r=0.995)
    r1 = guard(hip=V(0.20, 0, 0.82), pel=(14, 8, 0), chest=(18, 8, -2),
               hand_r=V(0.56, -0.13, 1.26), elb_r=V(-0.3, -0.5, -1), hand_l=V(0.52, 0.11, 1.20),
               foot_l=V(0.60, 0.11, 0.12), toe_l=V(0.88, 0.05, -0.35), foot_r=V(-0.24, -0.11, 0.08))
    r2 = mixp(r1, g, 0.5)
    r3 = mixp(r1, g, 0.82)
    return build("cross", [(K(0), g, "l"), (K(1), load, "io"), (K(2), load2, "io"), (K(3), mid, "s"), (K(4), hit, "s"),
                           (K(5), snap, "l"), (K(6), hold, "l"), (K(7), r1, "io"), (K(8), r2, "io"), (K(9), r3, "io"),
                           (K(10), g, "io")], nframes=K(10))


# ============================================================ chutes
@act
def kick_front():
    """chute médio com a perna de TRÁS (do lado da câmera), na altura do quadril: a bacia passa por cima do pé da
    frente, o joelho recolhe à frente do corpo, a perna estica inteira, o tronco inclina para trás. O pé de apoio não
    sai do lugar; recolhe à câmara e pousa atrás de novo."""
    g = guard()
    shift = guard(hip=V(0.14, 0, 0.870), pel=(14, 2, 0), chest=(22, 2, -2), head=(6, -4, 0),
                  hand_r=V(0.16, -0.14, 1.20), foot_r=V(-0.22, -0.11, 0.10), toe_r=V(0.6, -0.5, -0.62))
    lift = dict(shift, hip=V(0.31, 0, 0.880), pel=(8, 0, 0), chest=(18, -2, -2),
                foot_r=V(-0.04, -0.10, 0.30), knee_r=V(1, -0.2, 0.5), toe_r=V(0.6, -0.2, -0.78),
                hand_l=V(0.42, 0.12, 1.32), hand_r=V(0.10, -0.15, 1.24))
    ch = dict(lift, hip=V(0.33, 0, 0.885), pel=(0, -4, 0), chest=(12, -6, -2), head=(6, -2, 0),
              foot_r=V(0.10, -0.09, 0.58), knee_r=V(1, -0.1, 0.8), toe_r=V(0.5, -0.05, -0.86))
    ext = dict(ch, hip=V(0.30, 0, 0.885), pel=(-6, -12, 0), chest=(8, -16, -2), head=(8, 4, 0),
               foot_r=V(1.40, -0.08, 1.00), knee_r=V(0.2, -0.1, 1), toe_r=V(0.9, -0.02, 0.35), lext_r=0.999,
               hand_l=V(0.36, 0.12, 1.34), hand_r=V(0.02, -0.16, 1.26))
    snap = dict(ext, hip=V(0.31, 0, 0.885), pel=(-8, -14, 0), chest=(6, -18, -2), foot_r=V(1.45, -0.08, 1.01))
    hold = dict(ext, lext_r=0.995)
    rech = dict(ch, hip=V(0.32, 0, 0.885), foot_r=V(0.30, -0.09, 0.60))
    low = dict(lift, hip=V(0.24, 0, 0.880), foot_r=V(-0.06, -0.10, 0.22))
    land = guard(hip=V(0.12, 0, 0.872), foot_r=V(-0.26, -0.11, 0.08))
    return build("kick_front", [(K(0), g, "l"), (K(1), shift, "io"), (K(2), lift, "io"), (K(3), ch, "s"), (K(4), ext, "s"),
                                (K(5), snap, "l"), (K(6), dict(ext, foot_r=V(0.80, -0.09, 0.80), lext_r=0.93), "o"),
                                (K(7), rech, "io"), (K(8), low, "io"), (K(9), land, "io"), (K(10), g, "io")], nframes=K(10))


@act
def kick_round():
    """chute alto com a perna da frente: afunda e põe a bacia sobre o pé de trás (2 desenhos, rampa), o joelho sobe
    à frente do corpo (bem adiante da bacia, nunca colado ao peito), a perna estica inteira na altura da cabeça
    (~1,5 m) com o tronco inclinado para trás; o pé de apoio gira na ponta. Recolhe à câmara e pousa em rampa."""
    g = guard()
    coil = guard(hip=V(-0.03, 0, 0.855), pel=(22, 6, 0), chest=(30, 8, -2), head=(6, -6, 0),
                 hand_l=V(0.40, 0.11, 1.30), hand_r=V(0.16, -0.14, 1.20),
                 foot_l=V(0.30, 0.11, 0.10), toe_l=V(0.88, 0.05, -0.30), knee_r=V(0.8, -0.5, 0.2),
                 foot_r=V(-0.19, -0.11, 0.09))
    over = dict(coil, hip=V(-0.06, 0, 0.865), foot_r=V(-0.13, -0.11, 0.08), pel=(26, 0, 0), chest=(32, -2, -2),
                foot_l=V(0.22, 0.11, 0.24), knee_l=V(1, 0.1, 0.4), toe_l=V(0.7, 0.05, -0.7),
                toe_r=V(0.35, -0.85, -0.47))
    ch = dict(over, hip=V(-0.07, 0, 0.875), pel=(30, -6, 0), chest=(34, -8, -2), head=(6, -2, 0),
              foot_l=V(0.12, 0.10, 0.80), knee_l=V(1, 0.05, 0.55), toe_l=V(0.5, 0.05, -0.85),
              hand_l=V(0.30, 0.14, 1.46), elb_l=V(-0.3, 0.6, -1), hand_r=V(-0.14, -0.18, 1.08), elb_r=V(-0.2, -0.6, -1))
    whip = dict(ch, hip=V(-0.06, 0, 0.885), pel=(34, -14, 0), chest=(36, -16, -2), head=(8, 4, 0),
                foot_l=V(0.52, 0.07, 1.38), knee_l=V(0.6, 0, 1), toe_l=V(0.7, 0.0, 0.1), lext_l=0.90)
    high = dict(whip, hip=V(-0.06, 0, 0.895), pel=(36, -22, 0), chest=(38, -26, -2), head=(10, 10, 0),
                foot_l=V(1.05, 0.05, 1.90), knee_l=V(0.4, 0, 1), toe_l=V(0.8, 0.0, 0.55), lext_l=0.999,
                hand_l=V(0.24, 0.14, 1.48), hand_r=V(-0.24, -0.18, 1.06), toe_r=V(0.0, -0.95, -0.3))
    snap = dict(high, hip=V(-0.055, 0, 0.895), pel=(38, -24, 0), chest=(40, -28, -2), foot_l=V(1.14, 0.05, 1.93))
    hold = dict(high, lext_l=0.995)
    back = dict(whip, foot_l=V(0.50, 0.08, 1.24), lext_l=0.94, pel=(32, -14, 0), chest=(34, -16, -2))
    rech = dict(ch, hip=V(-0.06, 0, 0.875), foot_l=V(0.16, 0.10, 0.76))
    low = dict(over, hip=V(-0.05, 0, 0.865), foot_l=V(0.24, 0.11, 0.26))
    land = guard(hip=V(0.0, 0, 0.860), foot_l=V(0.36, 0.11, 0.08), foot_r=V(-0.15, -0.11, 0.08), pel=(22, 6, 0), chest=(30, 8, -2))
    sett = mixp(land, g, 0.55)
    return build("kick_round", [(K(0), g, "l"), (K(1), coil, "io"), (K(2), over, "io"), (K(3), ch, "s"), (K(4), whip, "s"),
                                (K(5), high, "s"), (K(6), snap, "l"), (K(7), hold, "l"), (K(8), back, "io"),
                                (K(9), rech, "io"), (K(10), low, "io"), (K(11), land, "io"), (K(12), sett, "io"),
                                (K(13), mixp(sett, g, 0.7), "io"), (K(14), g, "io")], nframes=K(14))


# ============================================================ dano e defesa
@act
def hit_high():
    """golpe no rosto: cabeça e tronco vão para trás, dobra na cintura, braços abrem um pouco à frente; volta."""
    g = guard()
    snap = guard(hip=V(-0.07, 0, 0.875), pel=(18, -6, 0), chest=(26, -20, 2), head=(6, -34, 4),
                 hand_l=V(0.16, 0.20, 1.50), elb_l=V(-0.4, 0.5, -0.6), hand_r=V(-0.02, -0.24, 1.40), elb_r=V(-0.4, -0.6, -0.6),
                 grip_l="claw", grip_r="claw", foot_l=V(0.28, 0.11, 0.08))
    peak = dict(snap, hip=V(-0.09, 0, 0.870), chest=(26, -24, 2), head=(6, -38, 4))
    rec = mixp(peak, g, 0.45)
    return build("hit_high", [(K(0), g, "l"), (K(1), snap, "s"), (K(2), peak, "l"), (K(3), peak, "l"),
                              (K(4), rec, "io"), (K(5), mixp(peak, g, 0.8), "io"), (K(6), g, "io")], nframes=K(6))


@act
def hit_low():
    """golpe na barriga: dobra para a frente na cintura, bacia vai para trás, mãos fecham na barriga; volta."""
    g = guard()
    fold = guard(hip=V(-0.09, 0, 0.850), pel=(18, 20, 0), chest=(24, 38, 0), head=(6, 12, 0),
                 hand_l=V(0.26, 0.12, 1.02), elb_l=V(-0.4, 0.5, -0.4), hand_r=V(0.12, -0.18, 1.00), elb_r=V(-0.5, -0.6, -0.2),
                 grip_l="claw", grip_r="claw")
    peak = dict(fold, hip=V(-0.11, 0, 0.845), chest=(24, 42, 0))
    rec = mixp(peak, g, 0.45)
    return build("hit_low", [(K(0), g, "l"), (K(1), fold, "s"), (K(2), peak, "l"), (K(3), peak, "l"),
                             (K(4), rec, "io"), (K(5), mixp(peak, g, 0.8), "io"), (K(6), g, "io")], nframes=K(6))


@act
def block():
    """defesa: os dois antebraços em pé diante do rosto, de perfil; a mão de trás (perto) na frente da outra."""
    g = guard()
    par = guard(hip=V(-0.05, 0, 0.865), pel=(18, 6, 0), chest=(24, 10, -2), head=(6, 8, 0),
                hand_l=V(0.30, 0.08, 1.56), elb_l=V(0.5, 0.3, -1), wrist_l=(0, 10, 0),
                hand_r=V(0.26, -0.10, 1.46), elb_r=V(0.4, -0.3, -1),
                foot_l=V(0.28, 0.11, 0.08))
    return build("block", [(K(0), g, "l"), (K(1), mixp(g, par, 0.6), "s"), (K(2), par, "s"), (K(3), par, "l")],
                 nframes=K(3))


# ============================================================ agachado
@act
def crouch():
    c0 = crouch_pose()
    c1 = crouch_pose(hip=V(-0.02, 0, 0.515), hand_l=V(0.44, 0.10, 0.98), hand_r=V(0.22, -0.13, 0.85), head=(6, -12, 0))
    return build("crouch", [(K(0), c0, "l"), (K(2), c1, "io"), (K(4), c0, "io"), (K(6), c1, "io"), (K(8), c0, "io")],
                 loop=True, offset=keyspin(15.0))


@act
def crouch_down():
    return build("crouch_down", [(K(0), guard(), "l"), (K(1), mixp(guard(), crouch_pose(), 0.6), "s"),
                                 (K(2), crouch_pose(), "s")], nframes=K(2))


@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.05, 0, 0.52), chest=(24, 20, -2), head=(6, 6, 0),
                      hand_l=V(0.32, 0.08, 1.18), elb_l=V(0.5, 0.3, -1), wrist_l=(0, 10, 0),
                      hand_r=V(0.28, -0.10, 1.08), elb_r=V(0.4, -0.3, -1))
    return build("crouch_block", [(K(0), crouch_pose(), "l"), (K(1), mixp(crouch_pose(), blk, 0.6), "s"),
                                  (K(2), blk, "s")], nframes=K(2))


@act
def crouch_punch():
    """soco agachado curto com a mão da frente: enrola 1 desenho, a bacia avança e o braço estica reto na altura do
    ombro agachado."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.04, 0, 0.53), chest=(22, 16, -2), hand_l=V(0.36, 0.11, 1.00))
    hit = crouch_pose(hip=V(0.05, 0, 0.52), pel=(24, 14, 0), chest=(42, 14, -2), head=(10, -12, 0),
                      hand_l=V(0.98, 0.03, 1.02), elb_l=V(-0.2, 0.3, -1), ext_l=0.999, clav_l=(12, 0, 0),
                      hand_r=V(0.18, -0.13, 0.90), foot_l=V(0.34, 0.13, 0.08))
    snap = dict(hit, hip=V(0.06, 0, 0.52), chest=(44, 15, -2), clav_l=(14, 0, 0))
    return build("crouch_punch", [(K(0), c, "l"), (K(1), ant, "io"), (K(2), hit, "s"), (K(3), snap, "l"),
                                  (K(4), dict(hit, ext_l=0.99), "l"), (K(5), mixp(hit, c, 0.6), "io"), (K(6), c, "io")],
                 nframes=K(6))


@act
def crouch_kick():
    """rasteira: afunda, a mão de trás apoia no chão ao lado do corpo, a perna da frente varre reta e horizontal rente
    ao chão; o tronco vai para trás (lado oposto à perna). Volta à agachada em dois tempos."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.06, 0, 0.44), pel=(20, 16, 0), chest=(26, 22, -2), head=(6, -14, 0),
                      hand_r=V(0.02, -0.30, 0.12), elb_r=V(-0.6, -0.6, 0.3), grip_r="open",
                      hand_l=V(0.40, 0.10, 0.90),
                      foot_l=V(0.28, 0.13, 0.08), knee_l=V(1, 0.3, 0.5),
                      foot_r=V(-0.20, -0.14, 0.08), knee_r=V(1, -0.4, 0.5))
    mid = dict(ant, hip=V(-0.12, 0, 0.36), pel=(22, 8, 0), chest=(28, 10, -2), head=(6, -10, 0),
               foot_l=V(0.62, 0.12, 0.09), knee_l=V(0.6, 0.2, 1), toe_l=V(0.9, 0.05, 0.1), lext_l=0.92,
               hand_r=V(-0.02, -0.30, 0.10), hand_l=V(0.36, 0.11, 0.84))
    full = dict(mid, hip=V(-0.15, 0, 0.34), pel=(24, 2, 0), chest=(30, 4, -2), head=(8, -8, 0),
                foot_l=V(1.20, 0.10, 0.08), knee_l=V(0.2, 0.1, 1), toe_l=V(0.6, 0.0, 0.8), lext_l=0.999,
                hand_l=V(0.32, 0.12, 0.80))
    snap = dict(full, foot_l=V(1.24, 0.10, 0.08), hip=V(-0.14, 0, 0.34))
    hold = dict(full, lext_l=0.995)
    back = dict(mid, foot_l=V(0.56, 0.12, 0.09))
    return build("crouch_kick", [(K(0), c, "l"), (K(1), ant, "io"), (K(2), mid, "s"), (K(3), full, "s"), (K(4), snap, "l"),
                                 (K(5), hold, "l"), (K(6), hold, "l"), (K(7), back, "io"), (K(8), mixp(ant, c, 0.4), "io"),
                                 (K(9), c, "io")], nframes=K(9))


# ============================================================ pulo e no ar
@act
def jump():
    """agacha, sobe esticado (q2: em pé na mola do especial), encolhe no alto e desce abrindo as pernas."""
    g = guard()
    sq = guard(hip=V(-0.02, 0, 0.72), pel=(18, 14, 0), chest=(26, 16, -2), head=(6, -8, 0),
               hand_l=V(0.40, 0.11, 1.06), hand_r=V(0.18, -0.13, 0.98),
               foot_l=V(0.26, 0.11, 0.08), foot_r=V(-0.22, -0.11, 0.08), knee_l=V(1, 0.12, 0.3))
    take = guard(hip=V(0.0, 0, 1.02), pel=(18, -2, 0), chest=(26, -2, -2), head=(6, -8, 0),
                 hand_l=V(0.40, 0.12, 1.52), hand_r=V(0.20, -0.14, 1.42),
                 foot_l=V(0.10, 0.11, 0.10), toe_l=V(0.4, 0.05, -0.92), foot_r=V(-0.10, -0.11, 0.10), toe_r=V(0.35, -0.1, -0.93),
                 lext_l=0.995, lext_r=0.995)
    rise = air_pose(hip=V(0.0, 0, 1.01), foot_l=V(0.10, 0.12, 0.40), foot_r=V(-0.08, -0.12, 0.34),
                    knee_l=V(1, 0.1, 0.3), knee_r=V(1, -0.1, 0.3), pel=(18, 8, 0), chest=(26, 10, -2))
    top = air_pose()
    fall = air_pose(foot_l=V(0.12, 0.12, 0.34), foot_r=V(-0.10, -0.12, 0.28), pel=(18, 8, 0), chest=(26, 8, -2),
                    knee_l=V(1, 0.1, 0.2), knee_r=V(1, -0.1, 0.2))
    land = guard(hip=V(0.0, 0, 0.96), foot_l=V(0.24, 0.11, 0.12), foot_r=V(-0.20, -0.11, 0.10),
                 toe_l=V(0.7, 0.05, -0.7), toe_r=V(0.45, -0.5, -0.75))
    return build("jump", [(K(0), g, "l"), (K(1), sq, "s"), (K(2), take, "s"), (K(3), rise, "io"), (K(4), top, "io"),
                          (K(9), top, "l"), (K(11), fall, "io"), (K(13), land, "io")], nframes=K(13), offset=keyspin(30.0))


@act
def jump_kick():
    """chute no ar: a perna da frente estica para a frente e para baixo, a outra recolhe o joelho, tronco para trás."""
    a = air_pose()
    ch = air_pose(foot_l=V(0.20, 0.12, 0.64), knee_l=V(1, 0, 0.5), toe_l=V(0.6, 0.05, -0.7),
                  pel=(20, 6, 0), chest=(26, 4, -2))
    meio = air_pose(pel=(22, -2, 0), chest=(26, -6, -2), head=(8, -4, 0),
                    foot_l=V(0.56, 0.08, 0.50), knee_l=V(0.6, 0, 1), toe_l=V(0.8, 0.0, -0.4), lext_l=0.92)
    ext = air_pose(pel=(24, -8, 0), chest=(26, -14, -2), head=(8, 2, 0),
                   foot_l=V(1.05, 0.06, 0.36), knee_l=V(0.3, 0, 1), toe_l=V(0.9, 0.0, -0.3), lext_l=0.999,
                   foot_r=V(-0.04, -0.12, 0.62), knee_r=V(1, -0.1, 0.6),
                   hand_l=V(0.30, 0.13, 1.32), hand_r=V(0.10, -0.15, 1.24))
    return build("jump_kick", [(K(0), a, "l"), (K(1), ch, "io"), (K(2), meio, "s"), (K(3), ext, "s"), (K(7), ext, "l")],
                 nframes=K(7))


@act
def jump_punch():
    """soco no ar com a mão da frente, para a frente e para baixo, corpo compacto (o florete da Mola Real sai daqui)."""
    a = air_pose()
    ant = air_pose(chest=(22, 18, -2), hand_l=V(0.32, 0.12, 1.36))
    hit = air_pose(pel=(22, 20, 0), chest=(38, 26, -2), head=(10, 4, 0),
                   hand_l=V(0.95, 0.04, 0.80), elb_l=V(-0.2, 0.3, -1), ext_l=0.999, clav_l=(12, 0, 0),
                   hand_r=V(0.16, -0.14, 1.20))
    return build("jump_punch", [(K(0), a, "l"), (K(1), ant, "io"), (K(2), hit, "s"), (K(5), hit, "l")], nframes=K(5))


# ============================================================ especial (Saudação, Reverência, Golpe) — evento "lancar" no desenho 7
LANCAR_Q = 7
@act
def special():
    """saudação de esgrima (punho da frente erguido diante do rosto, lâmina em pé), corte curto para a frente,
    reverência (tronco inclinado, mão da lâmina baixa ao lado) e a estocada longa (fente): passo largo, braço da
    frente todo esticado na altura do ombro, braço de trás estendido para trás, perna de trás reta. Volta à guarda."""
    g = guard()
    sal = guard(hip=V(-0.03, 0, 0.885), pel=(18, 0, 0), chest=(24, -2, -2), head=(6, -8, 0),
                hand_l=V(0.22, 0.10, 1.56), elb_l=V(0.2, 0.6, -1), wrist_l=(0, -20, 0),
                hand_r=V(-0.08, -0.16, 1.02), elb_r=V(-0.4, -0.6, -0.6), grip_r="open",
                foot_l=V(0.22, 0.11, 0.08))
    cut = dict(sal, hand_l=V(0.62, 0.08, 1.30), elb_l=V(-0.2, 0.5, -1), ext_l=0.95)
    bow = guard(hip=V(-0.08, 0, 0.87), pel=(18, 18, 0), chest=(24, 34, -2), head=(6, 18, 0),
                hand_l=V(0.34, 0.24, 0.92), elb_l=V(-0.2, 0.8, -0.4), hand_r=V(0.04, -0.12, 1.20), elb_r=V(-0.3, -0.6, -1),
                grip_r="open", foot_l=V(0.26, 0.11, 0.08))
    load = guard(hip=V(-0.10, 0, 0.83), pel=(20, 6, 0), chest=(26, 6, -2), head=(6, -6, 0),
                 hand_l=V(0.26, 0.11, 1.30), elb_l=V(-0.4, 0.5, -1),
                 hand_r=V(-0.34, -0.20, 1.50), elb_r=V(-0.3, -0.4, -1), grip_r="open",
                 foot_l=V(0.30, 0.11, 0.10), knee_r=V(0.8, -0.5, 0.3))
    go = dict(load, hip=V(0.10, 0, 0.78), pel=(24, 8, 0), chest=(34, 8, -2),
              hand_l=V(0.80, 0.07, 1.30), ext_l=0.90, hand_r=V(-0.46, -0.20, 1.40),
              foot_l=V(0.56, 0.11, 0.14), toe_l=V(0.88, 0.05, -0.3))
    lunge = dict(go, hip=V(0.30, 0, 0.70), pel=(26, 10, 0), chest=(40, 10, -2), head=(8, -10, 0),
                 hand_l=V(1.50, 0.03, 1.22), elb_l=V(-0.2, 0.3, -1), ext_l=0.999, clav_l=(12, 0, 0),
                 hand_r=V(-0.60, -0.22, 1.30), elb_r=V(0, -0.4, -1), ext_r=0.97,
                 foot_l=V(0.82, 0.11, 0.08), knee_l=V(1, 0.1, 0.2), toe_l=V(0.88, 0.05, -0.47),
                 foot_r=V(-0.30, -0.11, 0.08), toe_r=V(0.3, -0.85, -0.47), lext_r=0.995)
    snap = dict(lunge, hip=V(0.32, 0, 0.695), chest=(42, 11, -2))
    r1 = dict(mixp(lunge, load, 0.4), foot_l=V(0.66, 0.11, 0.12), ext_l=0.96, ext_r=0.97, lext_r=0.997)
    r2 = mixp(r1, g, 0.5)
    keys = [(K(0), g, "l"), (K(1), sal, "s"), (K(2), sal, "l"), (K(3), cut, "s"), (K(4), bow, "io"), (K(5), load, "io"),
            (K(6), go, "s"), (K(LANCAR_Q), lunge, "s"), (K(8), snap, "l"), (K(9), lunge, "l"), (K(10), r1, "io"),
            (K(12), r2, "io"), (K(14), mixp(r2, g, 0.8), "io"), (K(15), g, "io")]
    def spin(f, P):
        P = dict(P); P["key"] = 45.0 * 2 * ((min(f, K(LANCAR_Q)) - 1) // 2); return P
    a = build("special", keys, nframes=K(15), offset=spin)
    a["evento"] = {"lancar": LANCAR_Q}
    return a


# ============================================================ queda, levantar, vitória, intro
@act
def knockdown():
    """queda em arco: cabeça e tronco para trás, o corpo tomba de costas num arco, bate, quica pouco e fica deitado."""
    snap = guard(hip=V(-0.08, 0, 0.88), pel=(18, -10, 0), chest=(24, -28, 0), head=(6, -38, 0),
                 hand_l=V(0.20, 0.30, 1.48), elb_l=V(-0.6, 0.5, -0.4), hand_r=V(0.00, -0.30, 1.44), elb_r=V(-0.6, -0.5, -0.4),
                 grip_l="claw", grip_r="claw")
    arch = dict(snap, hip=V(-0.16, 0, 0.86), pel=(16, -24, 0), chest=(20, -40, 0), head=(6, -50, 0),
                foot_l=V(0.20, 0.11, 0.10), foot_r=V(-0.10, -0.11, 0.10), knee_l=V(1, 0, 0.2), knee_r=V(1, 0, 0.2),
                hand_l=V(-0.10, 0.34, 1.40), hand_r=V(-0.20, -0.34, 1.36))
    tilt = dict(arch, hip=V(-0.30, 0, 0.66), pel=(12, -48, 0, 8), chest=(14, -58, 0, 10), head=(6, -60, 0, 10),
                foot_l=V(0.30, 0.11, 0.24), foot_r=V(0.16, -0.11, 0.30), hand_l=V(-0.46, 0.36, 1.00), hand_r=V(-0.50, -0.36, 0.96))
    slam = lying_pose(hip=V(-0.12, 0, 0.18), foot_l=V(0.78, 0.13, 0.34), foot_r=V(0.70, -0.14, 0.40),
                      toe_l=V(0.4, 0.2, 0.9), toe_r=V(0.4, -0.2, 0.9))
    bounce = lying_pose(hip=V(-0.11, 0, 0.24), pel=(0, -80, 0, 28), chest=(0, -80, 0, 32), head=(0, -66, 0, 32),
                        foot_l=V(0.80, 0.13, 0.20), foot_r=V(0.72, -0.14, 0.26))
    lie = lying_pose()
    return build("knockdown", [(K(0), snap, "s"), (K(1), arch, "io"), (K(3), tilt, "i"), (K(5), slam, "i"),
                               (K(7), bounce, "o"), (K(9), lie, "i"), (K(11), dict(lie, head=(0, -82, 0, 34)), "io"),
                               (K(15), lie, "l")], nframes=K(15))


@act
def getup():
    """levanta em 4 desenhos: senta, recolhe as pernas apoiado nas mãos, agacha e sobe na guarda."""
    lie = lying_pose()
    sit = guard(hip=V(-0.14, 0, 0.19), pel=(20, -30, 0, 10), chest=(26, -4, 0, 10), head=(6, -4, 0, 6),
                hand_l=V(-0.36, 0.32, 0.10), elb_l=V(-0.6, 0.4, 0.2), hand_r=V(-0.34, -0.36, 0.10), elb_r=V(-0.6, -0.4, 0.2),
                foot_l=V(0.66, 0.13, 0.09), knee_l=V(0, 0, 1), toe_l=V(0.6, 0.1, 0.6),
                foot_r=V(0.58, -0.14, 0.09), knee_r=V(0, -0.1, 1), toe_r=V(0.6, -0.1, 0.6), grip_l="open", grip_r="open")
    tuck = guard(hip=V(-0.08, 0, 0.38), pel=(20, 14, 0), chest=(26, 30, 0), head=(6, 0, 0),
                 foot_l=V(0.14, 0.13, 0.08), foot_r=V(-0.04, -0.14, 0.08), knee_l=V(1, 0.3, 0.6), knee_r=V(1, -0.3, 0.6),
                 hand_l=V(0.16, 0.24, 0.08), elb_l=V(-0.2, 0.5, 0.2), hand_r=V(0.20, -0.32, 0.08), elb_r=V(-0.2, -0.5, 0.2),
                 grip_l="open", grip_r="open")
    sq = crouch_pose(hip=V(-0.04, 0, 0.56))
    rise = guard(hip=V(-0.02, 0, 0.80))
    g = guard()
    return build("getup", [(K(0), lie, "l"), (K(1), lie, "l"), (K(3), sit, "io"), (K(4), sit, "l"), (K(7), tuck, "io"),
                           (K(9), sq, "io"), (K(11), rise, "io"), (K(13), g, "io")], nframes=K(13), offset=keyspin(-30.0))


@act
def victory():
    """saudação de esgrima completa: guarda -> punho erguido diante do rosto -> corte de lado -> reverência com a mão
    de trás no peito -> ergue-se orgulhoso, queixo alto, punho da frente na cintura. Chave girando solta."""
    g = guard()
    sal = guard(hip=V(0.0, 0, 0.92), pel=(18, 0, 0), chest=(24, -4, -2), head=(6, -10, 0),
                hand_l=V(0.20, 0.10, 1.60), elb_l=V(0.2, 0.6, -1), wrist_l=(0, -20, 0),
                hand_r=V(-0.10, -0.18, 1.00), elb_r=V(-0.4, -0.6, -0.6), grip_r="open",
                foot_l=V(0.18, 0.11, 0.08), foot_r=V(-0.14, -0.11, 0.08), toe_r=V(0.5, -0.7, -0.47))
    swp = dict(sal, hand_l=V(0.50, 0.36, 1.06), elb_l=V(0, 0.7, -0.6), ext_l=0.98)
    bow = dict(swp, hip=V(-0.06, 0, 0.91), pel=(18, 18, 0), chest=(24, 38, -2), head=(6, 34, 0),
               hand_l=V(0.22, 0.44, 0.84), hand_r=V(0.12, -0.10, 1.10), elb_r=V(-0.3, -0.6, -1))
    proud = guard(hip=V(0.0, 0, 0.93), pel=(18, -2, 0), chest=(26, -6, -2), head=(6, -16, 0),
                  hand_l=V(0.04, 0.26, 0.98), elb_l=V(0.2, 0.8, 0), grip_l="fist",
                  hand_r=V(0.18, -0.14, 1.32), elb_r=V(-0.3, -0.6, -1), grip_r="open",
                  foot_l=V(0.18, 0.11, 0.08), foot_r=V(-0.14, -0.11, 0.08), toe_r=V(0.5, -0.7, -0.47))
    keys = [(K(0), g, "l"), (K(2), sal, "io"), (K(4), sal, "l"), (K(7), swp, "io"), (K(9), swp, "l"), (K(11), bow, "io"),
            (K(15), bow, "l"), (K(18), proud, "s"), (K(22), proud, "l")]
    return build("victory", keys, nframes=K(22), offset=keyspin(30.0))


@act
def intro():
    """desligado e caído; a chave dá corda (catraca) e ele liga travando cada junta até a guarda."""
    g = guard()
    slump = guard(hip=V(-0.02, 0, 0.88), pel=(18, 10, 0), chest=(22, 34, -2), head=(6, 50, 0),
                  hand_l=V(0.08, 0.22, 0.86), elb_l=V(-0.6, 0.4, 0), grip_l="claw",
                  hand_r=V(0.00, -0.26, 0.84), elb_r=V(-0.6, -0.4, 0), grip_r="claw",
                  foot_l=V(0.14, 0.11, 0.08), foot_r=V(-0.12, -0.11, 0.08), knee_l=V(1, 0, 0), knee_r=V(0.8, -0.5, 0),
                  toe_r=V(0.6, -0.6, -0.47))
    s1 = dict(slump, chest=(26, 6, -2), head=(6, -6, 0))
    s2 = dict(s1, hand_r=g["hand_r"], elb_r=g["elb_r"], grip_r="fist")
    s3 = dict(s2, hand_l=g["hand_l"], elb_l=g["elb_l"], grip_l="fist")
    keys = [(K(0), slump, "l"), (K(6), slump, "l"), (K(8), s1, "s"), (K(10), s2, "s"), (K(12), s3, "s"),
            (K(15), g, "s"), (K(17), g, "l")]
    def wind(f, P):
        P = dict(P); P["key"] = 60.0 * 2 * ((min(f, K(6)) - 1) // 2); return P
    return build("intro", keys, nframes=K(17), offset=wind)


# ============================================================ roupa: saia de placas da Shell
def fix_shell_weights():
    """zera os pesos negativos e refaz a saia de placas (Shell, z 0,72..0,99): pelve dominante no alto e mistura
    suave para as coxas embaixo, com o meio misturando as duas coxas -> nada de tira rígida que fica para trás."""
    ob = bpy.data.objects["Shell"]
    vg = {g.name: g for g in ob.vertex_groups}
    names = [g.name for g in ob.vertex_groups]
    SK = {"pelvis", "thigh_l", "thigh_r", "spine_01"}
    def ss(a, b, x):
        t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
    nneg = nfix = 0
    for v in ob.data.vertices:
        ws = {names[g.group]: g.weight for g in v.groups}
        if any(w < 0 for w in ws.values()):
            nneg += 1
            for n, w in list(ws.items()):
                if w < 0: ws[n] = 0.0
            tot = sum(ws.values()) or 1.0
            for n in ws: vg[n].add([v.index], ws[n] / tot, "REPLACE")
        z = v.co.z
        if not (0.72 <= z <= 0.99): continue
        if not ws or set(k for k, w in ws.items() if w > 1e-4) - SK: continue
        tot = sum(ws.values())
        if tot <= 1e-6: continue
        k = ss(0.72, 0.80, z) * (1.0 - ss(0.95, 0.99, z))           # 1 no miolo da saia, 0 nas bordas (continuidade)
        if k <= 0: continue
        T = 0.55 * (1.0 - ss(0.76, 0.95, z))                         # parte das coxas: 0,55 embaixo -> 0 no alto
        s = ss(-0.07, 0.07, v.co.x)                                   # 0 = lado direito, 1 = esquerdo, mistura no meio
        tgt = {"pelvis": 1.0 - T, "thigh_l": T * s, "thigh_r": T * (1 - s), "spine_01": 0.0}
        sp = ws.get("spine_01", 0.0) / tot
        if sp > 0: tgt = {n: w * (1 - sp) for n, w in tgt.items()}; tgt["spine_01"] = sp
        for n in SK:
            w = (1 - k) * ws.get(n, 0.0) / tot + k * tgt[n]
            if n in vg: vg[n].add([v.index], w, "REPLACE")
        nfix += 1
    print("SHELL pesos negativos corrigidos:", nneg, "vértices da saia refeitos:", nfix)


names = [n for n in ONLY if n in ACTS] if ONLY else list(ACTS)
for n in names:
    ACTS[n]()
if not ONLY or "shell" in sys.argv:
    fix_shell_weights()
for a in bpy.data.actions:
    a.use_fake_user = True
for pb in arm.pose.bones:
    pb.scale = (1, 1, 1)
for b in arm.data.bones:
    b.inherit_scale = "FULL"
arm.animation_data.action = bpy.data.actions["idle"]; arm.animation_data.action_slot = bpy.data.actions["idle"].slots[0]
bpy.ops.file.make_paths_absolute()
tmp = BL + ".tmp.blend"
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
os.replace(tmp, BL)
print("ANIM OK", sorted(a.name for a in bpy.data.actions))
