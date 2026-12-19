"""Iskra — todas as 23 ações (derivado de crysse_anim.py) da luta (poses à mão por IK, sistema derivado de ysolde_anim_sf.py, numa cópia).

uso: /home/ruina/bvenv/bin/python crysse_anim.py [-- acao1 acao2 ...]
Abre out/crysse/geo.blend (ou anim.blend se já existir e forem pedidas só algumas ações), cria as actions e salva
out/crysse/anim.blend (escrita atômica).

Coordenadas do personagem: V(frente, x, z) — frente = -Y do Blender (direita da tela); x = +X = lado ESQUERDO
dela (longe da câmera); z = altura. Câmera do lado -X: golpes de mão/perna esquerda abrem o peito para a câmera.
Diferenças para a Ysolde:
  - "stf": direção da lâmina do glaive (a mão direita é orientada para o bastão apontar para lá, com o plano da
    lâmina de frente para a câmera); "lg": a mão esquerda segura o bastão a lg metros do punho direito ao longo
    dele (negativo = para o lado do pé do bastão);
  - "ice": escala dos aglomerados de cristal (ossos crys_*), usada na intro (o gelo cresce) e no especial.
Estilo dela: postura alta e aberta, guarda de lança com o glaive apontado para a frente/cima e a mão esquerda
aberta (mão de feitiço); golpes de alcance com o bastão, chutes altos com a perna esquerda, giros do bastão.
"""
import sys, os, math, json
import bpy
from mathutils import Vector, Quaternion, Matrix

sys.path.insert(0, "/home/ruina/work/scripts")
OUT = "/root/anim3/iskra/"
SRC_BLEND = "/root/blends6/out/iskra/anim_jogo.blend"
BL = os.environ.get("ISKRA_BL", OUT + "anim_v3.blend")
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src = BL if (ONLY and os.path.exists(BL)) else SRC_BLEND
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
VEU = [n for n in ORDER if n.startswith("veu_")]
LEN0 = {b.name: (b.tail_local - b.head_local).length for b in BN}
# (v3) cajado.json não existe mais: recalcula com a mesma fórmula do iskra_build.py a partir do esqueleto
def _cajado():
    B = lambda n: BN[n].head_local.copy()
    H_R = B("hand_r"); mid_r = B("middle_01_r"); idx_r = B("index_01_r"); pk_r = B("pinky_01_r")
    hdir = (mid_r - H_R).normalized()
    S0 = idx_r - pk_r; S0 = (S0 - hdir * S0.dot(hdir)).normalized()
    N0 = hdir.cross(S0).normalized(); G0 = (H_R + mid_r) / 2 + hdir * 0.025
    return {"G0": list(G0), "S0": list(S0), "N0": list(N0), "U_BUTT": -0.70, "U_TIP": 0.66, "tip_extra": 0.0,
            "veil": [dict(k=k, th=th) for k, th in enumerate([100, 128, 156, 204, 232, 260])]}
GJ = _cajado()
VTH = {"veu_%d" % v["k"]: v["th"] for v in GJ["veil"]}
G0, S0, N0 = Vector(GJ["G0"]), Vector(GJ["S0"]), Vector(GJ["N0"])
U_TIP = GJ["U_TIP"] + GJ["tip_extra"]; U_BUTT = GJ["U_BUTT"]


K = 0.944   # Iskra é ~5,6% menor que a Crysse: todas as poses (alvos absolutos) escalam junto


def V(f, x, z):
    return Vector((x, -f, z)) * K


def Qax(ax, deg):
    return Quaternion(Vector(ax), math.radians(deg))


def ori(a, ofs=0.0):
    """(yaw, pitch, roll, twist): yaw>0 abre o peito para a câmera; pitch>0 inclina para a frente."""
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


N0A = {}
for s in "lr":
    u0 = (H0["lowerarm_" + s] - H0["upperarm_" + s]).normalized(); f0 = (H0["hand_" + s] - H0["lowerarm_" + s]).normalized()
    N0A["arm_" + s] = u0.cross(f0).normalized()
    t0 = (H0["calf_" + s] - H0["thigh_" + s]).normalized()
    N0A["leg_" + s] = Vector((0, -1, 0)).cross(t0).normalized()

Qr = lambda ax, a: Quaternion(ax, math.radians(a))
GRIP = {"fist": {}, "open": {}, "claw": {}, "spread": {}}
for s in "lr":
    for f in ("index", "middle", "ring", "pinky"):
        for k, a in ((1, 75), (2, 95), (3, 60)):
            GRIP["fist"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), a)
            GRIP["open"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), (6, 4, 2)[k - 1])
            GRIP["claw"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), (25, 35, 20)[k - 1])
            sp = {"index": -10, "middle": -3, "ring": 4, "pinky": 10}[f]
            GRIP["spread"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), (0, 2, 2)[k - 1]) @ (Qr((0, 0, 1), sp) if k == 1 else Quaternion())
    for g, vals in (("fist", (30, 30, 40)), ("open", (0, 5, 5)), ("claw", (10, 15, 15)), ("spread", (-10, 0, 0))):
        for k, a in enumerate(vals):
            GRIP[g][f"thumb_0{k + 1}_{s}"] = Qr((1, 0, 0), a)


def staff_Q(P):
    s = P["stf"].normalized()
    n = P.get("stf_n", V(0, 1, 0))
    return (basis_from(s, n) @ basis_from(S0, N0).transposed()).to_quaternion()


def staff_point(P, u):
    """ponto do bastão a u metros do punho (u = 0) — com o punho direito no alvo P['hand_r']."""
    Q = staff_Q(P)
    G = P["hand_r"] + Q @ (G0 - H0["hand_r"])
    return G + P["stf"].normalized() * u


def prep(P):
    P = dict(P)
    if "lg" in P and P["lg"] is not None:
        X = staff_point(P, P["lg"])
        sh = P["hip"] + V(0.0, 0.17, 0.48)
        P["hand_l"] = X + (sh - X).normalized() * 0.075
        P["grip_l"] = "fist"
    return P


def veil_dir(n, P, Qc, Hm):
    """tiras do véu: penduram pela gravidade (seguem só o giro do tronco), abrem em leque atrás dela como asas
    (P['veu'] 0..1), balançam (P['vsw']) e ficam atrás no movimento (P['vlag']); nunca entram no chão."""
    base, part = n[:-2], n[-1]
    th = VTH[base]; side = 1.0 if th < 180 else -1.0
    fw = Qc @ Vector((0, -1, 0)); fw.z = 0
    if fw.length < 1e-3: fw = Vector((0, -1, 0))
    fw.normalize(); yaw = Vector((0, -1, 0)).rotation_difference(fw)
    back = -fw
    d0 = D0[n]
    hang = yaw @ d0
    hang = hang + back * (P.get("vlag", 0.0) * (0.6 if part == "a" else 1.0)) + back * (0.10 * P.get("vsw", 0.0) * (1 + abs(side)))
    rank = {100: 0, 260: 0, 128: 1, 232: 1, 156: 2, 204: 2}[int(th)]
    phi = math.radians((62, 26, -8)[rank] + (-16 if part == "b" else 0))
    sidew = yaw @ Vector((side, 0, 0))
    opn = back * math.cos(phi) + sidew * (0.55 if part == "a" else 0.75) + Vector((0, 0, math.sin(phi)))
    d = slerp_dir(hang.normalized(), opn.normalized(), max(0.0, min(1.0, P.get("veu", 0.0))))
    h = Hm[n]; L = LEN0[n]; zmin = 0.03
    if h.z + d.z * L < zmin:                    # chão: deita a tira
        dz = max(-1.0, (zmin - h.z) / L)
        hz = Vector((d.x, d.y, 0))
        if hz.length < 1e-3: hz = back.copy()
        hz.normalize(); d = hz * math.sqrt(max(0.0, 1 - dz * dz)) + Vector((0, 0, dz))
    return d.normalized()


def solve(P):
    Rm, Hm, pend = {}, {}, {}
    Qp = ori(P["pel"]); Qc = ori(P["chest"]); Qh = ori(P.get("head", P["chest"]))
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
            nn_ = u.cross(f)
            if nn_.length < 1e-4: nn_ = P["elb_" + s].cross(u)
            nn_.normalize(); n0 = N0A["arm_" + s]
            R = align(n, u, nn_.cross(u), n0.cross(D0[n]))
            pend["lowerarm_" + s] = align("lowerarm_" + s, f, nn_.cross(f), n0.cross(D0["lowerarm_" + s]))
        elif n.startswith("thigh_"):
            s = n[-1]
            E, T, pp = ik2(Hm[n], P["foot_" + s], L_TH, L_CF, P["knee_" + s], P.get("lext_" + s, 0.997))
            u = (E - Hm[n]).normalized(); f = (T - E).normalized()
            nn_ = pp.cross(u).normalized(); n0 = N0A["leg_" + s]
            R = align(n, u, nn_.cross(u), n0.cross(D0[n]))
            pend["calf_" + s] = align("calf_" + s, f, nn_.cross(f), n0.cross(D0["calf_" + s]))
            td = P.get("toe_" + s, V(0.88, 0, -0.47))
            pend["foot_" + s] = align("foot_" + s, td, nn_.cross(td), n0.cross(D0["foot_" + s]))
        elif n in pend:
            R = pend[n]
        elif n.startswith("veu_"):
            R = D0[n].rotation_difference(veil_dir(n, P, Qc, Hm)) @ R0[n]
        elif n == "hand_r" and "stf" in P:
            R = staff_Q(P) @ R0[n]
        elif n.startswith("hand_"):
            R = inherit
            w = P.get("wrist_" + n[-1])
            if w: R = ori(w) @ R
        else:
            R = inherit
            g = GRIP[P.get("grip_" + n[-1], "fist")] if n[-1] in "lr" and not n.startswith("veu") else {}
            if n in g: R = (Rm[p] @ REL[n]) @ g[n]
        Rm[n] = R
    return Rm, Hm


SMEAR = ["upperarm_l", "lowerarm_l", "upperarm_r", "lowerarm_r", "thigh_l", "calf_l", "thigh_r", "calf_r"]
for _n in ("hand_l", "hand_r", "foot_l", "foot_r"):
    arm.data.bones[_n].inherit_scale = "FULL"      # (v3) sem smear: escala 1 em tudo


_prev = {}
def key_pose(P, frame):
    P = prep(P)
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
    for n in ORDER:                       # (v3) sem smear: escala 1,0 em todos os ossos e quadros
        arm.pose.bones[n].scale = (1.0, 1.0, 1.0)
    return Hm


EASE = {"io": lambda t: t * t * (3 - 2 * t), "o": lambda t: 1 - (1 - t) ** 2, "oo": lambda t: 1 - (1 - t) ** 3,
        "i": lambda t: t * t, "l": lambda t: t}


def lerp_val(a, b, t):
    if isinstance(a, Vector):
        return a.lerp(b, t)
    if isinstance(a, (tuple, list)):
        a = list(a) + [0] * (4 - len(a)); b = list(b) + [0] * (4 - len(b))
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)): return a + (b - a) * t
    return a if t < 0.5 else b


def slerp_dir(a, b, t):
    a = a.normalized(); b = b.normalized()
    d = max(-1.0, min(1.0, a.dot(b)))
    if d > 0.9995: return a.lerp(b, t).normalized()
    ax = a.cross(b)
    if ax.length < 1e-6: ax = V(0, 1, 0)
    ang = math.acos(d)
    return (Quaternion(ax.normalized(), ang * t) @ a).normalized()


def expand(keys):
    out, cur = [], {}
    for f, d, e in keys:
        cur = dict(cur); cur.update(d)
        if "lg" not in d and "hand_l" in d: cur.pop("lg", None)
        out.append((f, cur, e))
    return out


def sample(keys, f):
    if f <= keys[0][0]: return keys[0][1]
    for (fa, A, _), (fb, Bk, e) in zip(keys, keys[1:]):
        if fa <= f <= fb:
            t = EASE[e]((f - fa) / (fb - fa)) if fb > fa else 1.0
            if ("lg" in A) != ("lg" in Bk):        # mão esquerda entra/sai do bastão: interpola a posição resolvida
                A = prep(A); Bk = prep(Bk); A.pop("lg", None); Bk.pop("lg", None)
            out = {}
            for k in set(A) | set(Bk):
                a = A.get(k, Bk.get(k)); b = Bk.get(k, a)
                if k == "stf": out[k] = slerp_dir(a, b, t)
                else: out[k] = lerp_val(a, b, t)
            return out
    return keys[-1][1]


def _fcurves(act):
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    return action_get_channelbag_for_slot(act, act.slots[0]).fcurves


def build(name, keys, nframes=None, loop=False, offset=None, props=None):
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
        if offset: P = offset(f, P)
        key_pose(P, f)
    if not act.slots: pass
    arm.animation_data.action_slot = act.slots[0]
    for fc in _fcurves(act):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    for k, v in (props or {}).items(): act[k] = v
    print("ACTION", name, last, "quadros (", len(range(1, last + 1, 2)), "sprites )")
    return act


