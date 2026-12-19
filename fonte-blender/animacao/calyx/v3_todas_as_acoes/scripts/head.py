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
OUTD = "/root/anim3/calyx/"
BL = OUTD + "anim_v3.blend"
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src = BL if (ONLY and os.path.exists(BL)) else "/root/blends6/out/calyx/anim.blend"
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


YAW_OFS = {"pel": 0.0, "chest": 0.0, "head": 0.0}   # v3: poses escritas já no giro efetivo (0 = perfil)   # o idle retargetado é mais fechado que as poses à mão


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


SW = {"l": 0.0, "r": 0.0}


def thigh_swing(Rm, s):
    """ângulo (rad) da coxa para a frente no plano da bacia (>0 = joelho à frente)."""
    Rp = Rm["pelvis"] @ R0["pelvis"].inverted()
    d = (Rm["thigh_" + s] @ R0["thigh_" + s].inverted()) @ D0["thigh_" + s]
    dl = Rp.inverted() @ d
    return math.atan2(-dl.y, -dl.z)


def key_pose(P, frame, aba):
    Rm, Hm = solve(P)
    for s in "lr":
        a = thigh_swing(Rm, s)
        # para trás a aba é empurrada (segue 60%); para a frente ela é puxada pela costura (35%), sem atravessar a perna
        SW[s] = max(-0.55, min(0.7, -0.35 * a if a > 0 else -0.6 * a))
    for n in ORDER:
        p = PAR[n]
        if n in ("aba_c", "aba_l", "aba_r"):
            inh = Rm[p] @ REL[n]
            ax = inh.inverted() @ ((Rm["pelvis"] @ R0["pelvis"].inverted()) @ XW)
            k = {"aba_c": 1.0, "aba_l": 0.85, "aba_r": 0.85}[n]
            # v3: além da mola, a aba acompanha a coxa do mesmo lado (a do meio, a média das duas)
            sw = {"aba_l": SW["l"], "aba_r": SW["r"], "aba_c": 0.5 * (SW["l"] + SW["r"])}[n]
            basis = Quaternion(ax.normalized(), aba[0] * k + sw)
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


ABA_END = {}


def build(name, keys, nframes=None, loop=False, offset=None, props=None, aba0=None):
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
    th, vel = aba0 if aba0 else (0.0, 0.0)
    seq = list(range(len(Ps))) * (3 if loop else 1)
    out = [0.0] * len(Ps)
    for k, i in enumerate(seq):
        pit, hp = info[i]
        hp0 = info[i - 1][1] if (i > 0 or loop) else hp
        v_f = -(hp.y - hp0.y) if (i > 0 or loop) else 0.0
        v_z = (hp.z - hp0.z) if (i > 0 or loop) else 0.0
        # v3: a aba pende na vertical (compensa a inclinação da bacia), mas nunca entra no chão: com a bacia baixa ela
        # deita para a frente (sob as coxas) ou para trás, o mínimo para a ponta ficar acima do chão
        w = 0.0
        hz = hp.z / 0.445
        if hz < 1.0:
            wmin = math.acos(max(0.0, min(1.0, hz)))
            w = -wmin if pit <= 0.1 else wmin
        tgt = (w - pit) + 5.0 * v_f - 2.0 * v_z + Ps[i].get("aba", 0.0)
        tgt = max(-1.0, min(1.6, tgt))
        acc = 0.30 * (tgt - th) - 0.32 * vel
        vel += acc; th += vel
        out[i] = th
    ABA_END[name] = (th, vel)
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


