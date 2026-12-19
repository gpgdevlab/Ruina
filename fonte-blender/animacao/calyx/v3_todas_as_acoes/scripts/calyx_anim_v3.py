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




# ============================================================ v3: pesos da saia (frente/lados seguem a coxa do mesmo lado)
def reweight_saia():
    """A frente e os lados da saia tinham 51% na bacia e só 9% em cada coxa: no chute a perna saía do meio do pano.
    Agora cada metade (esquerda/direita) segue a coxa do seu lado, cada vez mais quanto mais perto da barra, com uma
    costura suave no meio. As costas continuam nas abas (aba_c/l/r), que têm mola e acompanham a coxa."""
    import numpy as np
    o = bpy.data.objects["saia"]
    if o.get("v3_pesos"): return
    M = o.matrix_world
    G = {g.name: g for g in o.vertex_groups}
    for nm in ("thigh_l", "thigh_r", "pelvis"):
        if nm not in G: G[nm] = o.vertex_groups.new(name=nm)
    gi = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        co = M @ v.co
        old = {gi[g.group]: g.weight for g in v.groups}
        tot = sum(old.values()) or 1.0
        old = {k: w / tot for k, w in old.items()}
        # quanto da coxa: 0 na cintura (z 0,86) até 0,80 na barra (z 0,46)
        t = min(1.0, max(0.0, (0.86 - co.z) / 0.40))
        t = t * t * (3 - 2 * t) * 0.80
        # frente/lados (y < 0,04); costas ficam como estavam
        fr = min(1.0, max(0.0, (0.06 - co.y) / 0.08))
        if fr <= 0: continue
        sl = min(1.0, max(0.0, (co.x + 0.05) / 0.10))          # 0 = lado direito, 1 = lado esquerdo
        sl = sl * sl * (3 - 2 * sl)
        new = {k: w * (1 - t) for k, w in old.items() if not k.startswith("thigh_")}
        rest = sum(new.values())
        if rest < 1e-6: new = {"pelvis": 1 - t}
        new["thigh_l"] = new.get("thigh_l", 0) + t * sl
        new["thigh_r"] = new.get("thigh_r", 0) + t * (1 - sl)
        s2 = sum(new.values())
        new = {k: w / s2 for k, w in new.items()}
        mix = {k: fr * new.get(k, 0) + (1 - fr) * old.get(k, 0) for k in set(new) | set(old)}
        for k, w in mix.items():
            if k in G:
                if w > 1e-4: G[k].add([v.index], w, "REPLACE")
                else: G[k].remove([v.index])
    o["v3_pesos"] = 1


reweight_saia()


# ============================================================ poses-base v3 (perfil; giro efetivo: 0 = de lado, >0 abre o peito)
# Guarda única: a mesma em todas as ações que saem dela e voltam a ela.
def stance(**kw):
    """guarda de perfil: perna direita (perto da câmera) à frente, calcanhar de trás erguido, punho esquerdo no queixo,
    mão de vidro à frente na altura do peito (pronta para disparar). Peito só um pouco aberto (14 graus)."""
    P = dict(hip=V(0.0, 0.0, 0.90), pel=(10, 5, 0), chest=(14, 8, -2), head=(6, -4, 0),
             hand_l=V(0.24, 0.10, 1.40), elb_l=V(-0.3, 0.4, -1), hand_r=V(0.38, -0.12, 1.24), elb_r=V(-0.4, -0.35, -1),
             foot_l=V(-0.28, 0.15, 0.10), knee_l=V(1, 0.15, 0), toe_l=V(0.62, 0.15, -0.78),
             foot_r=V(0.22, -0.15, 0.08), knee_r=V(1, -0.15, 0), toe_r=V(0.80, -0.12, -0.60),
             grip_l="fist", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wrist_r=(0, 20, 0), wrist_l=(0, 0, 0),
             ext_l=0.997, ext_r=0.997, lext_l=0.997, lext_r=0.997,
             frasco=0.0, brilho=0.0, aba=0.0)
    P.update(kw); return P


def crouch_pose(**kw):
    P = stance(hip=V(-0.04, 0.0, 0.52), pel=(10, 20, 0), chest=(14, 26, -2), head=(6, -8, 0),
               hand_l=V(0.30, 0.10, 1.02), elb_l=V(-0.2, 0.4, -1), hand_r=V(0.42, -0.12, 0.90), elb_r=V(-0.3, -0.35, -1),
               foot_l=V(-0.26, 0.17, 0.10), knee_l=V(1, 0.25, 0.4), toe_l=V(0.6, 0.15, -0.8),
               foot_r=V(0.24, -0.17, 0.08), knee_r=V(1, -0.2, 0.3), toe_r=V(0.88, -0.1, -0.47))
    P.update(kw); return P


def air_pose(**kw):
    """no alto do pulo: corpo compacto, joelhos no peito, mãos em guarda."""
    P = stance(hip=V(0.0, 0.0, 1.02), pel=(10, 16, 0), chest=(12, 20, -2), head=(6, -10, 0),
               hand_l=V(0.28, 0.12, 1.30), elb_l=V(-0.2, 0.4, -1), hand_r=V(0.36, -0.12, 1.18), elb_r=V(-0.3, -0.35, -1),
               foot_l=V(-0.08, 0.14, 0.60), knee_l=V(1, 0.1, 0.6), toe_l=V(0.2, 0.1, -0.98),
               foot_r=V(0.08, -0.14, 0.56), knee_r=V(1, -0.1, 0.6), toe_r=V(0.25, -0.1, -0.97))
    P.update(kw); return P


def lying_pose(**kw):
    P = stance(hip=V(-0.05, 0.0, 0.17), pel=(0, -86, 0, 10), chest=(0, -88, 0, 12), head=(0, -72, 0, 16),
               hand_l=V(-0.36, 0.40, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.20, -0.44, 0.10), elb_r=V(0, -0.6, -0.4),
               foot_l=V(0.82, 0.14, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.2, 0.9),
               foot_r=V(0.72, -0.20, 0.16), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
               grip_l="claw", grip_r="claw")
    P.update(kw); return P


def shift(P, df, hip_only=False, hip_f=None):
    P = dict(P)
    if hip_f is not None:
        h = P["hip"] / SCL; P["hip"] = V(hip_f, h.x, h.z)
    for k in (("hip",) if hip_only else ("hip", "hand_l", "hand_r", "foot_l", "foot_r")):
        P[k] = P[k] + V(df, 0, 0)
    return P


def mixp(A, B, t):
    """pose intermediária entre duas especificações completas (t=0 -> A, t=1 -> B)."""
    return {k: lerp_val(A[k], B.get(k, A[k]), t) for k in A}


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


G = stance()
C = crouch_pose()
A = air_pose()


# ============================================================ andar / parado
@act
def idle():
    """quica leve nas pontas dos pés (duas vezes por ciclo); mãos acompanham com atraso; guarda fixa."""
    N = 20
    def bounce(f, P):
        t = (f - 1) / N
        b = math.sin(2 * math.pi * 2 * t) ** 2
        lag = math.sin(2 * math.pi * 2 * (t - 0.06)) ** 2
        P = dict(P)
        P["hip"] = P["hip"] + V(0.0, 0, -0.040 * b)
        c = list(P["chest"]); c[1] += 2.5 * b; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0.0, 0, -0.030 * lag)
        P["hand_r"] = P["hand_r"] + V(0.012 * math.sin(2 * math.pi * t), 0, -0.026 * lag)
        P["toe_l"] = V(0.62 + 0.10 * b, 0.15, -0.78 + 0.18 * b)
        P["aba"] = 0.05 * math.sin(2 * math.pi * 2 * (t - 0.1))
        return P
    return build("idle", [(1, G, "l"), (N + 1, G, "l")], loop=True, offset=bounce)


def step_cycle(name, sign):
    """6 tempos por passo, guarda mantida, corpo de perfil: o pé que avança sobe pouco (passo curto e leve)."""
    N = 16; S = 0.20
    fl0 = G["foot_l"] / SCL; fr0 = G["foot_r"] / SCL
    def cyc(f, P):
        t = ((f - 1) % N) / N
        P = dict(P)
        for foot, f0, ph in (("foot_r", fr0, 0.0), ("foot_l", fl0, 0.5)):
            u = (t - ph + 0.25) % 1.0            # começa no meio do apoio: q0 = guarda
            if u < 0.5:
                w = u / 0.5; e = w * w * (3 - 2 * w)
                df = sign * S * (e - 0.5); dz = 0.075 * math.sin(math.pi * w)
            else:
                w = (u - 0.5) / 0.5
                df = sign * S * (0.5 - w); dz = 0.0
            P[foot] = V(-f0.y + df, f0.x, f0.z + dz)
            if dz > 0.01: P["toe_" + foot[-1]] = V(0.5, 0.1 if foot[-1] == "l" else -0.1, -0.86)
        hop = abs(math.sin(2 * math.pi * 2 * t))
        P["hip"] = P["hip"] + V(0.010 * sign * math.sin(2 * math.pi * 2 * t), 0, -0.020 * (1 - hop))
        c = list(P["chest"]); c[1] += 3 * sign; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0, 0, 0.015 * math.sin(2 * math.pi * 2 * t + 1))
        P["hand_r"] = P["hand_r"] + V(0, 0, 0.015 * math.sin(2 * math.pi * 2 * t + 1.5))
        P["aba"] = (0.18 if sign > 0 else -0.08) + 0.06 * math.sin(2 * math.pi * 2 * t)
        return P
    return build(name, [(1, G, "l"), (N + 1, G, "l")], loop=True, offset=cyc)


@act
def walk_fwd():
    return step_cycle("walk_fwd", +1)


@act
def walk_back():
    return step_cycle("walk_back", -1)


# ============================================================ socos
@act
def jab():
    """jab da mão de vidro (a da frente): antecipação de 1 tempo (a mão recua um palmo), braço TODO esticado na
    altura do ombro com o ombro e o peito fechando para dentro do golpe, segura 2 tempos (o especial usa o q4),
    volta para a guarda."""
    prep = stance(hip=V(-0.01, 0, 0.895), chest=(18, 9, -2), hand_r=V(0.30, -0.12, 1.30), elb_r=V(-0.6, -0.3, -0.7),
                  grip_r="fist", wrist_r=(0, 8, 0))
    hit = stance(hip=V(0.14, 0, 0.86), pel=(4, 12, 0), chest=(-4, 22, -2), head=(2, 10, 0),
                 hand_r=V(1.25, -0.06, 1.42), elb_r=V(-0.3, -0.2, -1), ext_r=0.999, grip_r="fist", wrist_r=(0, 0, -40),
                 clav_r=(-10, 0, 0), hand_l=V(0.24, 0.08, 1.43),
                 foot_r=V(0.32, -0.15, 0.08), foot_l=V(-0.25, 0.15, 0.11), toe_l=V(0.42, 0.15, -0.9), knee_l=V(1, 0.1, 0.1))
    snap = dict(hit, hand_r=V(1.28, -0.06, 1.42))
    back = mixp(hit, G, 0.55); back["ext_r"] = 0.997; back["grip_r"] = "fist"
    return build("jab", [(1, G, "io"), (3, prep, "io"), (5, hit, "oo"), (7, snap, "l"), (9, hit, "l"),
                         (11, back, "io"), (13, G, "io")])


@act
def cross():
    """direto da mão de trás (luva): antecipação de 2 tempos (bacia recua, punho armado na bochecha, peito fecha),
    passo largo do pé da frente, a bacia e o ombro entram, o braço estica inteiro na altura do ombro; o giro do peito
    fica limitado (24 graus) para os ombros não virarem de frente; a mão de vidro volta ao queixo."""
    load = stance(hip=V(-0.06, 0, 0.885), pel=(4, 5, 0), chest=(4, 6, -3), head=(4, -2, 0),
                  hand_l=V(0.12, 0.13, 1.42), elb_l=V(-0.6, 0.4, -0.7), hand_r=V(0.36, -0.12, 1.30), grip_r="fist")
    hit = stance(hip=V(0.17, 0, 0.85), pel=(16, 8, 0), chest=(24, 12, 0), head=(12, -2, 0),
                 hand_l=V(1.45, 0.02, 1.36), elb_l=V(-0.3, 0.3, -1), ext_l=0.999, clav_l=(14, 0, 0), wrist_l=(0, 0, 30),
                 hand_r=V(0.30, -0.10, 1.40), elb_r=V(-0.4, -0.3, -1), grip_r="fist", wrist_r=(0, 0, 0),
                 foot_r=V(0.36, -0.15, 0.08), foot_l=V(-0.20, 0.14, 0.12), toe_l=V(0.35, 0.1, -0.93), knee_l=V(1, 0.05, 0.1),
                 aba=0.15)
    mid = mixp(load, hit, 0.5); mid.update(hand_l=V(0.62, 0.06, 1.40), elb_l=V(-0.5, 0.3, -0.8), ext_l=0.80)
    r1 = mixp(hit, load, 0.40); r1["ext_l"] = 0.997
    r2 = mixp(G, r1, 0.40)
    return build("cross", [(1, G, "io"), (3, mixp(G, load, 0.5), "io"), (6, load, "io"), (8, mid, "l"), (10, hit, "oo"),
                           (12, hit, "l"), (15, r1, "io"), (18, r2, "io"), (21, G, "io")])


# ============================================================ chutes (perna esquerda, a de trás; pé direito fixo)
@act
def kick_front():
    """chute frontal médio: bacia passa por cima do pé da frente em rampa, joelho recolhe na frente do corpo, a perna
    estica inteira na altura do quadril (sola para a frente), o tronco inclina para trás; o pé de apoio não sai do
    lugar; recolhe o joelho e pousa atrás."""
    shift_ = stance(hip=V(0.05, 0, 0.91), pel=(10, 3, 0), chest=(12, 4, -2),
                    foot_l=V(-0.26, 0.15, 0.13), toe_l=V(0.40, 0.15, -0.90), knee_l=V(1, 0.15, 0.2),
                    hand_r=V(0.34, -0.13, 1.30), grip_r="fist")
    ch = stance(hip=V(0.10, 0, 0.93), pel=(10, -4, 0), chest=(10, -6, -2), head=(6, -6, 0),
                foot_l=V(0.12, 0.08, 0.56), knee_l=V(1, 0.0, 0.7), toe_l=V(0.5, 0, -0.85),
                hand_l=V(0.15, 0.13, 1.33), hand_r=V(0.32, -0.14, 1.32), grip_r="fist")
    ext = dict(ch, hip=V(0.17, 0, 0.94), pel=(10, -24, 0), chest=(8, -34, -2), head=(6, -8, 0),
               foot_l=V(1.10, 0.06, 1.02), knee_l=V(0.3, 0, 1), toe_l=V(0.45, 0, 0.89), lext_l=0.999,
               hand_l=V(0.03, 0.16, 1.23), elb_l=V(0.1, 0.4, -1), hand_r=V(0.28, -0.14, 1.42), aba=0.3)
    opening = mixp(ch, ext, 0.5); opening.update(foot_l=V(0.60, 0.07, 0.86), knee_l=V(0.8, 0.0, 0.8), toe_l=V(0.5, 0, 0.2),
                                                  lext_l=0.997)
    land = stance(hip=V(0.03, 0, 0.895), foot_l=V(-0.24, 0.15, 0.12), toe_l=V(0.5, 0.15, -0.85), aba=0.1)
    return build("kick_front", [(1, G, "io"), (3, shift_, "io"), (5, ch, "o"), (7, ext, "oo"), (9, dict(ext, foot_l=V(1.13, 0.06, 0.97)), "l"),
                                (12, dict(ext, foot_l=V(1.12, 0.06, 0.96)), "l"), (14, opening, "io"),
                                (15, dict(ch, hip=V(0.12, 0, 0.93)), "io"), (18, dict(land, hip=V(0.09, 0, 0.90)), "io"), (21, G, "io")])


@act
def kick_round():
    """chute alto (forte): antecipação maior (agacha e recolhe), a bacia vai em rampa até ficar sobre o pé de apoio,
    o joelho sobe na frente do corpo, a perna estica inteira na altura da cabeça, NO PLANO da tela; o tronco tomba
    para trás (lado oposto), o braço esquerdo vai para baixo e para trás equilibrando e o direito guarda o rosto."""
    coil = stance(hip=V(0.09, 0, 0.86), pel=(10, 9, 0), chest=(16, 13, -2), head=(6, -2, 0),
                  hand_l=V(0.22, 0.12, 1.34), hand_r=V(0.32, -0.14, 1.26), grip_r="fist")
    ch = stance(hip=V(0.13, 0, 0.93), pel=(12, -6, 0), chest=(10, -10, -3), head=(6, -6, 0),
                foot_l=V(0.12, 0.10, 0.80), knee_l=V(1, 0.0, 0.9), toe_l=V(0.4, 0, -0.9),
                toe_r=V(0.75, -0.30, -0.58),
                hand_l=V(0.16, 0.15, 1.32), hand_r=V(0.30, -0.15, 1.40), grip_r="fist", aba=0.15)
    whip = dict(ch, hip=V(0.14, 0, 0.945), pel=(14, -18, 2), chest=(8, -22, 3), head=(6, -4, 0),
                foot_l=V(0.70, 0.08, 1.30), knee_l=V(0.6, 0, 1), toe_l=V(0.8, 0, 0.5), lext_l=0.997,
                hand_l=V(0.04, 0.18, 1.24), elb_l=V(0.0, 0.4, -1))
    ext = dict(whip, hip=V(0.15, 0, 0.95), pel=(16, -26, 4), chest=(8, -32, 5), head=(6, -8, 0),
               foot_l=V(1.00, 0.06, 1.62), knee_l=V(-0.2, 0, 1), toe_l=V(0.7, 0, 0.7), lext_l=0.999,
               hand_l=V(-0.08, 0.20, 1.14), elb_l=V(0.2, 0.4, -1), hand_r=V(0.28, -0.16, 1.44), aba=0.35)
    hold = dict(ext, foot_l=V(1.02, 0.06, 1.64))
    fol = dict(ext, foot_l=V(0.74, 0.07, 1.36), knee_l=V(0.6, 0, 1), lext_l=0.997, pel=(14, -18, 2), chest=(8, -22, 3),
               hand_l=V(-0.06, 0.19, 1.16))
    rech = dict(ch, hip=V(0.13, 0, 0.92), hand_l=V(0.12, 0.14, 1.30))
    land = stance(hip=V(0.07, 0, 0.88), foot_l=V(-0.25, 0.15, 0.12), toe_l=V(0.5, 0.15, -0.85), aba=0.15)
    return build("kick_round", [(1, G, "io"), (4, coil, "io"), (7, mixp(coil, ch, 0.6), "o"), (9, ch, "o"), (11, whip, "l"),
                                (13, ext, "oo"), (15, hold, "l"), (17, hold, "l"), (19, fol, "io"), (22, rech, "io"),
                                (25, land, "io"), (28, G, "io")])


# ============================================================ reações
def HIT_HI():
    return stance(hip=V(-0.07, 0, 0.865), pel=(8, -6, 0), chest=(14, -22, -4), head=(10, -40, 0),
                  hand_l=V(0.14, 0.20, 1.47), elb_l=V(-0.6, 0.4, -0.5), hand_r=V(0.28, -0.15, 1.34), elb_r=V(-0.6, -0.3, -0.6),
                  grip_r="claw", grip_l="claw", foot_l=V(-0.30, 0.15, 0.10), aba=-0.2)


@act
def hit_high():
    """golpe no rosto: cabeça e tronco vão para trás, dobra na cintura, mãos abertas; volta em 2 tempos."""
    hit = HIT_HI()
    reb = dict(hit, hip=V(-0.05, 0, 0.88), chest=(14, -14, -3), head=(8, -22, 0), hand_r=V(0.32, -0.14, 1.30))
    return build("hit_high", [(1, G, "o"), (3, hit, "oo"), (6, hit, "l"), (9, reb, "io"), (13, G, "io")])


@act
def hit_low():
    """golpe na barriga: dobra para a frente na cintura, quadril vai para trás, mãos fechando na frente da barriga."""
    hit = stance(hip=V(-0.13, 0, 0.84), pel=(8, 24, 0), chest=(12, 42, 0), head=(6, 22, 0),
                 hand_l=V(0.27, 0.10, 1.25), elb_l=V(-0.5, 0.4, -0.6), hand_r=V(0.40, -0.12, 1.10), elb_r=V(-0.5, -0.3, -0.6),
                 grip_r="claw", foot_l=V(-0.30, 0.15, 0.10), aba=0.2)
    reb = dict(hit, hip=V(-0.09, 0, 0.86), chest=(12, 30, 0), head=(6, 10, 0))
    return build("hit_low", [(1, G, "o"), (3, hit, "oo"), (6, hit, "l"), (9, reb, "io"), (13, G, "io")])


@act
def block():
    """antebraços empilhados na frente do rosto (luva na testa, vidro no queixo), cabeça baixa atrás deles, corpo recuado.
    O q1 já é a pose cheia (o Espelho do Braço segura este quadro)."""
    blk = stance(hip=V(-0.08, 0, 0.85), pel=(8, 2, 0), chest=(10, 6, -2), head=(4, 18, 0),
                 hand_r=V(0.38, -0.08, 1.40), elb_r=V(0.8, -0.2, -1), grip_r="fist", wrist_r=(0, 0, 0),
                 hand_l=V(0.34, 0.02, 1.50), elb_l=V(0.8, 0.2, -1), foot_l=V(-0.30, 0.15, 0.10))
    return build("block", [(1, G, "io"), (3, blk, "o"), (6, blk, "l")])


# ============================================================ agachados
@act
def crouch():
    def breath(f, P):
        s = math.sin(2 * math.pi * (f - 1) / 16)
        P = dict(P)
        P["hip"] = P["hip"] + V(0, 0, 0.010 * s)
        c = list(P["chest"]); c[1] += 2.0 * s; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0, 0, 0.012 * s); P["hand_r"] = P["hand_r"] + V(0, 0, 0.010 * s)
        return P
    return build("crouch", [(1, C, "l"), (17, C, "l")], loop=True, offset=breath)


@act
def crouch_down():
    """desce em 4 tempos (rampa: a bacia nunca salta mais de ~8 px por desenho)."""
    return build("crouch_down", [(1, G, "io"), (3, mixp(G, C, 0.30), "l"), (5, mixp(G, C, 0.70), "l"), (7, C, "io")])


@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.09, 0, 0.49), pel=(8, 14, 0), chest=(10, 14, -2), head=(4, 18, 0),
                      hand_r=V(0.40, -0.08, 1.06), elb_r=V(0.8, -0.2, -1), grip_r="fist", wrist_r=(0, 0, 0),
                      hand_l=V(0.36, 0.02, 1.14), elb_l=V(0.8, 0.2, -1))
    return build("crouch_block", [(1, C, "io"), (3, blk, "o"), (6, blk, "l")])


@act
def crouch_punch():
    """soco agachado curto com a mão de vidro (a da frente): recua um palmo e estica inteira na altura do ombro."""
    ant = crouch_pose(hip=V(-0.06, 0, 0.51), chest=(18, 25, -2), hand_r=V(0.32, -0.12, 0.98), elb_r=V(-0.6, -0.3, -0.7),
                      grip_r="fist", wrist_r=(0, 8, 0))
    hit = crouch_pose(hip=V(0.05, 0, 0.51), pel=(6, 20, 0), chest=(-2, 22, -2), head=(2, -6, 0),
                      hand_r=V(1.15, -0.06, 0.98), elb_r=V(-0.3, -0.2, -1), ext_r=0.999, grip_r="fist", wrist_r=(0, 0, -40),
                      clav_r=(-10, 0, 0), hand_l=V(0.26, 0.10, 1.08))
    back = mixp(hit, C, 0.5); back["ext_r"] = 0.997
    return build("crouch_punch", [(1, C, "io"), (3, ant, "io"), (5, hit, "oo"), (8, hit, "l"), (10, back, "io"), (13, C, "io")])


@act
def crouch_kick():
    """rasteira: a bacia desce em rampa, o tronco inclina sobre a perna de apoio, as mãos ficam em guarda baixa e a perna
    esquerda varre longa e HORIZONTAL rente ao chão, com a ponta do pé para cima."""
    ant = crouch_pose(hip=V(-0.05, 0, 0.45), pel=(12, 24, 0), chest=(14, 32, 0), head=(6, -12, 0),
                      hand_l=V(0.28, 0.12, 0.94), hand_r=V(0.40, -0.12, 0.82), foot_l=V(-0.22, 0.17, 0.12))
    sweep = dict(ant, hip=V(0.03, 0.0, 0.30), pel=(14, 30, -3), chest=(14, 38, 0), head=(6, -18, 0),
                 foot_r=V(0.14, -0.20, 0.08), knee_r=V(1, -0.3, 0.7), toe_r=V(0.88, -0.1, -0.47),
                 hand_l=V(0.26, 0.14, 0.80), hand_r=V(0.42, -0.12, 0.68), knee_l=V(0.2, 0, 1))
    early = dict(sweep, hip=V(0.00, 0, 0.37), foot_l=V(0.30, 0.14, 0.12), knee_l=V(0.6, 0.1, 1), toe_l=V(0.7, 0.2, -0.3),
                 hand_l=V(0.27, 0.13, 0.87), hand_r=V(0.41, -0.12, 0.75))
    full = dict(sweep, foot_l=V(1.25, 0.08, 0.10), toe_l=V(0.95, 0.0, 0.25), lext_l=0.999, aba=0.3)
    ret = dict(sweep, foot_l=V(0.50, 0.12, 0.10), knee_l=V(0.6, 0.1, 1), hip=V(0.00, 0, 0.38),
               hand_l=V(0.28, 0.12, 0.88), hand_r=V(0.41, -0.12, 0.78))
    return build("crouch_kick", [(1, C, "io"), (3, ant, "io"), (5, early, "l"), (7, full, "oo"), (9, dict(full, foot_l=V(1.28, 0.08, 0.10)), "l"),
                                 (12, full, "l"), (15, ret, "io"), (19, C, "io")])


# ============================================================ pulo e ar
@act
def jump():
    """agacha, sobe esticada, encolhe no alto (joelhos no peito) e desce abrindo as pernas para pousar."""
    sq = stance(hip=V(-0.03, 0, 0.82), pel=(10, 14, 0), chest=(14, 18, -2), head=(6, 2, 0),
                hand_l=V(0.20, 0.12, 1.29), hand_r=V(0.32, -0.12, 1.14), toe_l=V(0.6, 0.15, -0.8))
    take = stance(hip=V(0.0, 0, 0.95), pel=(10, 0, 0), chest=(12, 2, -2), head=(6, -8, 0),
                  foot_l=V(-0.16, 0.14, 0.12), toe_l=V(0.3, 0.1, -0.95), foot_r=V(0.08, -0.14, 0.12), toe_r=V(0.35, -0.1, -0.94),
                  lext_l=0.999, lext_r=0.999,
                  hand_l=V(0.26, 0.12, 1.42), hand_r=V(0.34, -0.12, 1.30), aba=-0.3)
    top = dict(A, aba=0.1)
    fall = air_pose(foot_l=V(-0.14, 0.14, 0.34), foot_r=V(0.10, -0.14, 0.30), pel=(10, 8, 0), chest=(12, 12, -2),
                    knee_l=V(1, 0.1, 0.2), knee_r=V(1, -0.1, 0.2), toe_l=V(0.5, 0.1, -0.85), toe_r=V(0.5, -0.1, -0.85),
                    hand_l=V(0.27, 0.12, 1.36), hand_r=V(0.37, -0.12, 1.22), aba=0.4)
    land = stance(hip=V(0.0, 0, 0.88), aba=0.3)
    return build("jump", [(1, G, "io"), (3, sq, "io"), (5, take, "l"), (11, top, "l"), (19, top, "l"),
                          (23, fall, "io"), (27, land, "io")], props={"chao": "livre"})


@act
def jump_kick():
    """voadora: do corpo encolhido, o joelho vem na frente e a perna esquerda estica inteira em diagonal para baixo;
    a direita fica encolhida, o tronco inclina para trás, o braço de trás equilibra."""
    ch = air_pose(pel=(12, 6, 0), chest=(12, 2, -2), head=(6, -8, 0),
                  foot_l=V(0.16, 0.10, 0.66), knee_l=V(1, 0, 0.6), toe_l=V(0.6, 0.1, -0.7),
                  hand_l=V(0.14, 0.16, 1.32), hand_r=V(0.32, -0.14, 1.30), grip_r="fist")
    ext = air_pose(pel=(12, -24, 0), chest=(10, -30, -2), head=(6, -10, 0),
                   foot_l=V(1.05, 0.06, 0.72), knee_l=V(0.2, 0, 1), toe_l=V(0.75, 0.0, 0.2), lext_l=0.999,
                   foot_r=V(0.06, -0.14, 0.80), knee_r=V(1, -0.1, 0.9), toe_r=V(0.3, -0.1, -0.95),
                   hand_l=V(-0.08, 0.18, 1.38), elb_l=V(0.3, 0.4, -1), grip_l="open",
                   hand_r=V(0.22, -0.12, 1.38), grip_r="fist", aba=0.5)
    return build("jump_kick", [(1, A, "io"), (3, ch, "io"), (5, mixp(ch, ext, 0.55), "o"),
                               (7, ext, "oo"), (15, ext, "l")], props={"chao": "livre"})


@act
def jump_punch():
    """soco no ar com a mão de vidro esticada em diagonal para baixo, corpo compacto, pernas encolhidas."""
    ant = air_pose(chest=(18, 18, -2), hand_r=V(0.28, -0.12, 1.26), elb_r=V(-0.6, -0.3, -0.7), grip_r="fist")
    hit = air_pose(pel=(6, 20, 0), chest=(-2, 28, -2), head=(2, -4, 0),
                   hand_r=V(1.00, -0.06, 0.96), elb_r=V(-0.3, -0.2, -1), ext_r=0.999, grip_r="fist", wrist_r=(0, 0, -30),
                   clav_r=(-10, 0, 0), hand_l=V(0.24, 0.12, 1.28),
                   foot_l=V(-0.12, 0.14, 0.70), foot_r=V(0.04, -0.14, 0.66), aba=0.3)
    return build("jump_punch", [(1, A, "io"), (3, ant, "io"), (5, hit, "oo"), (11, hit, "l")], props={"chao": "livre"})


# ============================================================ especial (Amostra Viva / Catalisador)
SPECIAL_LANCAR_FRAME = 21          # frame (30 fps) em que o frasco deixa a mão (mesmo lugar de antes: quadro 10)
@act
def special():
    """DISPARO DO BRAÇO DE VIDRO: puxa o frasco da bandoleira, encaixa no braço, o braço de vidro estende devagar
    para a frente na altura do ombro com a luva firmando o pulso; recua um palmo e dá o tranco: a mão fecha e o frasco
    sai (quadro 'lancar'); o coice joga o braço um pouco para cima e ela volta à guarda."""
    grab = stance(hand_r=V(0.10, -0.06, 1.22), elb_r=V(-0.6, -0.3, -0.5), grip_r="claw", wrist_r=(0, 0, 0),
                  chest=(18, 12, -2), head=(6, 8, 0))
    pull = stance(hand_r=V(0.30, -0.12, 1.34), elb_r=V(-0.6, -0.3, -0.6), grip_r="fist", wrist_r=(0, -10, 0),
                  frasco=1.6, head=(6, 4, 0))
    aim1 = stance(hip=V(0.02, 0, 0.885), pel=(6, 6, 0), chest=(0, 8, -2), head=(2, -2, 0),
                  hand_r=V(0.66, -0.08, 1.42), elb_r=V(-0.5, -0.2, -0.8), ext_r=0.9, grip_r="fist", wrist_r=(0, -15, 0),
                  hand_l=V(0.40, -0.02, 1.36), elb_l=V(-0.4, 0.3, -1), grip_l="open", frasco=1.6,
                  foot_r=V(0.26, -0.15, 0.08))
    aim2 = dict(aim1, hip=V(0.04, 0, 0.88), hand_r=V(1.20, -0.06, 1.46), ext_r=0.985, hand_l=V(0.50, -0.04, 1.40),
                chest=(-4, 9, -2))
    cock = dict(aim2, hip=V(0.01, 0, 0.88), hand_r=V(0.78, -0.07, 1.44), ext_r=0.93, hand_l=V(0.40, -0.03, 1.38),
                chest=(2, 7, -2))
    rel = dict(aim2, hip=V(0.08, 0, 0.875), hand_r=V(1.40, -0.06, 1.48), ext_r=0.999, grip_r="open", wrist_r=(0, -25, 0),
               hand_l=V(0.30, 0.06, 1.36), grip_l="fist", chest=(-6, 10, -2), aba=0.2)
    kick = dict(rel, hip=V(0.03, 0, 0.88), hand_r=V(1.10, -0.06, 1.74), ext_r=0.97, chest=(-2, 2, -2), head=(2, -8, 0),
                frasco=0.0)
    keys = [(1, G, "io"), (4, grab, "io"), (8, pull, "o"), (12, aim1, "io"), (17, aim2, "io"), (19, cock, "io"),
            (SPECIAL_LANCAR_FRAME, rel, "oo"), (SPECIAL_LANCAR_FRAME + 1, dict(rel, frasco=0.0), "l"), (24, kick, "o"),
            (29, mixp(kick, G, 0.55), "io"), (35, G, "io")]
    return build("special", keys, props={"evento": {"lancar": (SPECIAL_LANCAR_FRAME - 1) // 2}})


# ============================================================ queda e levantar
@act
def knockdown():
    """começa na pose do golpe no rosto, o corpo sai em arco para trás (pernas sobem), bate deitada, quica e fica.
    Tudo em rampa de 2 em 2 quadros (nada salta mais de ~10 px por desenho)."""
    hit = HIT_HI()
    hit2 = dict(hit, hip=V(-0.13, 0, 0.84), chest=(12, -40, -2), head=(8, -50, 0), hand_r=V(0.22, -0.22, 1.36))
    arc1 = dict(hit, hip=V(-0.18, 0, 0.64), pel=(6, -30, 0, 4), chest=(8, -50, 0, 6), head=(6, -46, 0, 6),
                foot_r=V(0.24, -0.16, 0.16), knee_r=V(1, -0.1, 0.6), foot_l=V(-0.10, 0.14, 0.12),
                hand_l=V(-0.02, 0.26, 1.20), hand_r=V(0.06, -0.30, 1.12), aba=-0.4)
    arc2 = dict(arc1, hip=V(-0.22, 0, 0.50), pel=(4, -54, 0, 6), chest=(4, -66, 0, 8), head=(4, -58, 0, 10),
                foot_r=V(0.30, -0.18, 0.36), foot_l=V(0.12, 0.14, 0.26), knee_r=V(0.6, -0.1, 1), knee_l=V(0.6, 0.1, 1),
                toe_l=V(0.6, 0.1, 0.6), toe_r=V(0.6, -0.1, 0.6),
                hand_l=V(-0.20, 0.32, 0.98), hand_r=V(-0.12, -0.36, 0.94))
    arc3 = dict(arc2, hip=V(-0.16, 0, 0.38), pel=(2, -72, 0, 8), chest=(2, -80, 0, 10), head=(2, -66, 0, 12),
                foot_r=V(0.46, -0.20, 0.52), foot_l=V(0.40, 0.15, 0.44),
                hand_l=V(-0.28, 0.36, 0.78), hand_r=V(-0.18, -0.40, 0.74))
    slam = lying_pose(hip=V(-0.07, 0, 0.18), foot_l=V(0.62, 0.15, 0.42), foot_r=V(0.58, -0.20, 0.52),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -62, 0, 16),
                      hand_l=V(-0.34, 0.40, 0.50), hand_r=V(-0.22, -0.44, 0.48))
    bounce = lying_pose(hip=V(-0.05, 0, 0.22), pel=(0, -80, 0, 10), chest=(0, -78, 0, 12), head=(0, -58, 0, 14),
                        foot_l=V(0.74, 0.14, 0.24), foot_r=V(0.66, -0.20, 0.32), hand_l=V(-0.38, 0.40, 0.30), hand_r=V(-0.22, -0.44, 0.30))
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    return build("knockdown", [(1, hit, "l"), (3, hit2, "l"), (7, arc1, "l"), (13, arc2, "l"),
                               (17, arc3, "l"), (21, slam, "o"), (24, bounce, "io"), (27, lie, "io"), (31, lie, "l")])


@act
def getup():
    """levanta: senta apoiando as mãos, recolhe as pernas, fica de cócoras e sobe para a guarda (rampas de 3 em 3)."""
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    sit = lying_pose(hip=V(-0.10, 0, 0.22), pel=(4, -40, 0, 4), chest=(6, -20, 0, 4), head=(4, -4, 0, 2),
                     hand_l=V(-0.36, 0.30, 0.10), hand_r=V(-0.30, -0.34, 0.10), elb_l=V(1, 0.4, 0.3), elb_r=V(1, -0.4, 0.3),
                     foot_l=V(0.40, 0.15, 0.10), foot_r=V(0.34, -0.20, 0.12), knee_l=V(0.4, 0.1, 1), knee_r=V(0.4, -0.1, 1),
                     toe_l=V(0.6, 0.1, 0.6), toe_r=V(0.6, -0.1, 0.6), grip_l="open", grip_r="open")
    tuck = dict(sit, hip=V(-0.12, 0, 0.30), pel=(6, -10, 0, 0), chest=(8, 20, 0, 0), head=(6, -6, 0, 0),
                foot_l=V(-0.10, 0.17, 0.10), foot_r=V(0.10, -0.18, 0.08), knee_l=V(1, 0.2, 0.6), knee_r=V(1, -0.2, 0.6),
                toe_l=V(0.6, 0.15, -0.8), toe_r=V(0.8, -0.1, -0.6),
                hand_l=V(0.00, 0.30, 0.28), hand_r=V(0.12, -0.28, 0.30))
    squat = crouch_pose(hip=V(-0.08, 0, 0.50), foot_l=V(-0.24, 0.17, 0.10), foot_r=V(0.18, -0.17, 0.08),
                        hand_l=V(0.18, 0.12, 0.72), hand_r=V(0.30, -0.12, 0.62))
    dx = -0.04
    sit, tuck, squat = shift(sit, 0.0, hip_only=True), shift(tuck, dx * 0.5), shift(squat, dx)
    rise = shift(stance(hip=V(0.0, 0, 0.76), chest=(14, 16, -2), hand_l=V(0.24, 0.10, 1.18), hand_r=V(0.36, -0.12, 1.04)), dx)
    keys = [(1, lie, "l"), (6, sit, "l"), (12, tuck, "l"), (18, squat, "l"), (24, rise, "l"), (27, shift(G, dx), "l"),
            (28, shift(G, dx), "l")]
    return build("getup", keys, aba0=ABA_END.get("knockdown"))


# ============================================================ vitória / entrada
@act
def victory():
    """pose forte de perfil: tira o frasco do cinto e o ergue em diagonal para a frente e para cima com o braço de vidro
    todo esticado, punho esquerdo na cintura, peito para cima; o frasco pulsa."""
    tall = stance(hip=V(0.0, 0, 0.95), pel=(6, -2, 0), chest=(10, -6, 0), head=(4, -6, 0),
                  foot_l=V(-0.22, 0.15, 0.08), toe_l=V(0.85, 0.15, -0.5), foot_r=V(0.16, -0.15, 0.08), toe_r=V(0.9, -0.12, -0.4),
                  knee_l=V(1, 0.15, 0), knee_r=V(1, -0.15, 0),
                  hand_l=V(-0.02, 0.24, 1.00), elb_l=V(-0.4, 1, 0.0), grip_l="fist")
    pull = dict(tall, hand_r=V(0.10, -0.06, 1.22), elb_r=V(-0.6, -0.3, -0.5), grip_r="claw", wrist_r=(0, 0, 0))
    got = dict(tall, hand_r=V(0.30, -0.14, 1.34), grip_r="fist", frasco=1.6, head=(4, 8, 0))
    up = dict(tall, hand_r=V(0.75, -0.10, 2.15), elb_r=V(-0.4, -0.3, -1), ext_r=0.999, grip_r="fist", wrist_r=(0, -20, 0),
              frasco=1.8, brilho=0.4, head=(4, -26, 0), chest=(8, -12, 0), pel=(6, -4, 0))
    keys = [(1, G, "l"), (9, tall, "io"), (13, pull, "io"), (16, got, "o"), (20, dict(up, hand_r=V(0.50, -0.12, 1.66), ext_r=0.97), "l"),
            (24, up, "oo")]
    f = 26
    while f <= 47:
        keys.append((f, dict(up, brilho=1.25 if (f // 3) % 2 == 0 else 0.95), "io")); f += 3
    return build("victory", keys, nframes=47)


@act
def intro():
    """baixa os óculos com a luva, chacoalha o frasco no braço de vidro, guarda e entra em guarda num passo firme."""
    rel = stance(hip=V(0.0, 0, 0.95), pel=(6, -2, 0), chest=(10, -4, 0), head=(4, 4, 0),
                 foot_l=V(-0.16, 0.15, 0.08), toe_l=V(0.85, 0.15, -0.5), foot_r=V(0.10, -0.15, 0.08), toe_r=V(0.9, -0.12, -0.4),
                 knee_l=V(1, 0.15, 0), knee_r=V(1, -0.15, 0), hand_l=V(0.12, 0.16, 1.20), elb_l=V(-0.3, 1, -0.4), grip_l="open",
                 hand_r=V(0.26, -0.16, 1.14), elb_r=V(-0.4, -0.4, -0.8), grip_r="fist", wrist_r=(0, 0, 0), frasco=1.6)
    gog = dict(rel, hand_l=V(0.14, 0.04, 1.66), elb_l=V(-0.2, 0.8, -0.4), grip_l="point", head=(4, 0, 0))
    gog2 = dict(gog, hand_l=V(0.15, 0.04, 1.58), head=(4, 6, 0))
    shk_u = dict(rel, hand_r=V(0.40, -0.12, 1.36), head=(4, 12, 0), hand_l=V(0.16, 0.14, 1.32))
    shk_d = dict(shk_u, hand_r=V(0.38, -0.12, 1.27))
    stow = dict(rel, hand_r=V(0.12, -0.06, 1.22), elb_r=V(-0.6, -0.3, -0.5), grip_r="claw", hand_l=V(0.20, 0.13, 1.34),
                frasco=1.6, head=(4, 6, 0))
    step = stance(hip=V(0.0, 0, 0.88), chest=(14, 10, -2), hand_r=V(0.28, -0.12, 1.22))
    return build("intro", [(1, rel, "l"), (7, gog, "l"), (9, gog2, "io"), (15, shk_u, "l"), (17, shk_d, "io"),
                           (19, shk_u, "io"), (21, shk_d, "io"), (24, stow, "io"), (25, dict(stow, frasco=0.0), "l"),
                           (28, step, "io"), (32, G, "io")])


@act
def _retrato():
    P = stance(hand_r=V(0.30, -0.08, 1.50), elb_r=V(-0.4, -0.4, -1), grip_r="fist", wrist_r=(0, -20, 0), frasco=1.6,
               hand_l=V(0.22, 0.20, 1.16), head=(6, 4, 0), chest=(16, 8, -2))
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
for a in list(bpy.data.actions):
    if a.name not in ACTS: print("AVISO ação extra", a.name)
try:
    bpy.ops.file.make_paths_absolute()
except Exception as e:
    print("AVISO make_paths_absolute", e)
for im in bpy.data.images:
    if im.filepath: print("IMG", im.name, im.filepath, os.path.exists(bpy.path.abspath(im.filepath)))
tmp = BL + ".tmp.blend"
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
os.replace(tmp, BL)
print("SALVO", BL, len(bpy.data.actions), "acoes")
