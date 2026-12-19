"""Crysse — todas as 23 ações da luta (poses à mão por IK, sistema derivado de ysolde_anim_sf.py, numa cópia).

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
OUT = "/home/ruina/work/out/crysse/"
BL = OUT + "anim.blend"
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
src = BL if (ONLY and os.path.exists(BL)) else OUT + "geo.blend"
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
CRYS = [n for n in ORDER if n.startswith("crys_")]
GJ = json.load(open(OUT + "glaive.json"))
G0, S0, N0 = Vector(GJ["G0"]), Vector(GJ["S0"]), Vector(GJ["N0"])
U_TIP = GJ["U_TIP"] + GJ["tip_extra"]; U_BUTT = GJ["U_BUTT"]


def V(f, x, z):
    return Vector((x, -f, z))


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
        elif n == "hand_r" and "stf" in P:
            R = staff_Q(P) @ R0[n]
        elif n.startswith("hand_"):
            R = inherit
            w = P.get("wrist_" + n[-1])
            if w: R = ori(w) @ R
        else:
            R = inherit
            g = GRIP[P.get("grip_" + n[-1], "fist")] if n[-1] in "lr" and not n.startswith("crys") else {}
            if n in g: R = (Rm[p] @ REL[n]) @ g[n]
        Rm[n] = R
    return Rm, Hm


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
    ice = P.get("ice", 1.0)
    for n in CRYS:
        pb = arm.pose.bones[n]; k = ice if n != "crys_cr" else max(ice, P.get("ice_cr", ice))
        pb.scale = (k, k, k); pb.keyframe_insert("scale", frame=frame, group=n)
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


# ============================================================ poses-base
def stance(**kw):
    """guarda alta e aberta: pé direito (perto da câmera) à frente, glaive em diagonal apontando para a frente/cima,
    mão esquerda aberta na frente do peito (mão de feitiço)."""
    P = dict(hip=V(0.0, 0.0, 0.94), pel=(28, 2, 0), chest=(34, -2, 0), head=(12, -4, 0),
             hand_r=V(0.16, -0.26, 1.06), elb_r=V(-0.3, -0.6, -1), stf=V(0.78, 0, 0.62),
             hand_l=V(0.30, 0.06, 1.24), elb_l=V(-0.2, 0.6, -1), grip_l="spread", wrist_l=(0, -40, 0),
             foot_l=V(-0.25, 0.16, 0.075), knee_l=V(1, 0.35, 0), toe_l=V(0.62, 0.55, -0.45),
             foot_r=V(0.21, -0.14, 0.075), knee_r=V(1, -0.15, 0), toe_r=V(0.9, -0.15, -0.45),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    P.update(kw); return P


def crouch_pose(**kw):
    P = dict(hip=V(-0.04, 0.0, 0.54), pel=(26, 20, 0), chest=(32, 22, 0), head=(12, -14, 0),
             hand_r=V(0.20, -0.28, 0.78), elb_r=V(-0.3, -0.6, -1), stf=V(0.86, 0, 0.50),
             hand_l=V(0.30, 0.04, 0.90), elb_l=V(-0.2, 0.6, -1), grip_l="spread", wrist_l=(0, -40, 0),
             foot_l=V(-0.26, 0.20, 0.075), knee_l=V(1, 0.4, 0.4), toe_l=V(0.62, 0.55, -0.45),
             foot_r=V(0.27, -0.20, 0.075), knee_r=V(1, -0.3, 0.3), toe_r=V(0.9, -0.15, -0.45),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    P.update(kw); return P


def air_pose(**kw):
    P = dict(hip=V(0.0, 0.0, 1.00), pel=(24, 16, 0), chest=(30, 20, 0), head=(12, -14, 0),
             hand_r=V(0.16, -0.26, 1.10), elb_r=V(-0.3, -0.6, -1), stf=V(0.30, 0, 1.0),
             hand_l=V(0.26, 0.10, 1.20), elb_l=V(-0.2, 0.6, -1), grip_l="open", wrist_l=(0, -30, 0),
             foot_l=V(-0.18, 0.15, 0.70), knee_l=V(1, 0.15, 0.6), toe_l=V(0.1, 0.1, -1.0),
             foot_r=V(-0.02, -0.14, 0.62), knee_r=V(1, -0.1, 0.6), toe_r=V(0.2, -0.1, -0.98),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    P.update(kw); return P


def lying_pose(**kw):
    """deitada de costas (cabeça para trás), glaive no chão ao longo do corpo."""
    P = dict(hip=V(-0.05, 0.0, 0.17), pel=(0, -86, 0, 18), chest=(0, -88, 0, 22), head=(0, -70, 0, 30),
             hand_l=V(-0.55, 0.42, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.30, -0.50, 0.11), elb_r=V(0, -0.6, -0.4),
             stf=V(1.0, -0.12, -0.04), grip_l="claw",
             foot_l=V(0.88, 0.16, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.25, 0.9),
             foot_r=V(0.80, -0.22, 0.12), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), ice=1.0)
    P.update(kw); return P


def shift(P, df):
    P = dict(P)
    for k in ("hip", "hand_l", "hand_r", "foot_l", "foot_r"):
        if k in P: P[k] = P[k] + V(df, 0, 0)
    return P


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


def osc(f, n, ph=0.0):
    return math.sin(2 * math.pi * ((f - 1) / n + ph))


# ============================================================ ações em pé
@act
def idle():
    base = stance()
    def breath(f, P):
        s = osc(f, 24); c = osc(f, 24, 0.25)
        P = dict(P)
        P["hip"] = P["hip"] + V(0, 0, 0.010 * s)
        ch = list(P["chest"]); ch[1] += 1.5 * s; P["chest"] = tuple(ch)
        P["hand_r"] = P["hand_r"] + V(0.006 * c, 0, 0.012 * s)
        P["stf"] = (P["stf"] + V(0, 0, 0.05 * c)).normalized()
        P["hand_l"] = P["hand_l"] + V(0.012 * c, 0, 0.016 * s)
        return P
    return build("idle", [(1, base, "l"), (25, base, "l")], loop=True, offset=breath, props={"loop": True})


def walk(name, sign):
    base = stance()
    n = 24; A = 0.13
    def gait(f, P):
        ph = ((f - 1) % n) / n
        P = dict(P)
        for foot, off in (("foot_r", 0.0), ("foot_l", 0.5)):
            q = (ph + off) % 1.0
            if q < 0.55:                       # apoio: escorrega para trás (andar no lugar)
                u = q / 0.55; dx = A * (1 - 2 * u); lift = 0.0
            else:                              # balanço: volta para a frente erguendo o pé
                u = (q - 0.55) / 0.45; dx = A * (-1 + 2 * (u * u * (3 - 2 * u))); lift = 0.07 * math.sin(math.pi * u)
            dx *= sign
            P[foot] = P[foot] + V(dx, 0, lift)
        P["hip"] = P["hip"] + V(0.015 * sign, 0, -0.012 * math.cos(4 * math.pi * ph))
        s = math.sin(2 * math.pi * ph)
        P["stf"] = (P["stf"] + V(0, 0, 0.04 * s)).normalized()
        P["hand_r"] = P["hand_r"] + V(0.01 * s, 0, 0.01 * math.cos(4 * math.pi * ph))
        P["hand_l"] = P["hand_l"] + V(-0.015 * s * sign, 0, 0.008 * math.cos(4 * math.pi * ph))
        pl = list(P["pel"]); pl[0] += 4 * s; P["pel"] = tuple(pl)
        return P
    return build(name, [(1, base, "l"), (n + 1, base, "l")], loop=True, offset=gait, props={"loop": True})


@act
def walk_fwd(): return walk("walk_fwd", 1)


@act
def walk_back(): return walk("walk_back", -1)


def _mixp(A, B, t):
    """mistura duas poses completas (mesmo estado de lg)."""
    out = {}
    for k in set(A) | set(B):
        a = A.get(k, B.get(k)); b = B.get(k, a)
        out[k] = slerp_dir(a, b, t) if k == "stf" else lerp_val(a, b, t)
    return out


@act
def jab():
    """Palma de Geada (rodada "golpes naturais"): a mão esquerda (de feitiço) recua um palmo, a bacia baixa 1 cm,
    o pé da frente desliza, o peso vai à frente e o ombro esquerdo avança (peito abre para a câmera); a palma
    estende de verdade na altura do rosto girando o punho, a mão do glaive sobe guardando o queixo; volta pelo
    mesmo caminho. Alta e rápida, sobe na ponta do pé de trás."""
    st = stance()
    prep = stance(hip=V(-0.015, 0, 0.93), pel=(25, 3, 0), chest=(28, 2, 0),
                  hand_l=V(0.23, 0.08, 1.28), elb_l=V(-0.5, 0.6, -0.7), grip_l="open", wrist_l=(0, -25, 0),
                  hand_r=V(0.13, -0.25, 1.10), stf=V(0.62, 0, 0.78))
    hit = stance(hip=V(0.075, 0, 0.925), pel=(40, 5, 0), chest=(60, 7, 0), head=(18, -2, 0),
                 hand_l=V(0.86, 0.02, 1.42), elb_l=V(-0.2, 0.5, -1), ext_l=0.999, grip_l="spread",
                 wrist_l=(0, -78, 0), clav_l=(-14, 0, 0),
                 hand_r=V(0.10, -0.22, 1.24), elb_r=V(-0.3, -0.6, -1), stf=V(0.30, 0, 0.95),
                 foot_r=V(0.29, -0.14, 0.075), knee_r=V(1, -0.2, 0.1),
                 foot_l=V(-0.22, 0.16, 0.10), toe_l=V(0.62, 0.40, -0.68), knee_l=V(1, 0.3, 0.1))
    push = dict(hit, hand_l=V(0.88, 0.02, 1.41), hip=V(0.085, 0, 0.92))
    ret = _mixp(push, st, 0.55); ret["hand_l"] = V(0.40, 0.06, 1.34); ret["wrist_l"] = (0, -45, 0)
    # rodada "corpo normal" (17/12): chaves nos quadros ímpares (= sprites); meio do golpe com o cotovelo dobrado
    mid = _mixp(prep, hit, 0.5); mid["ext_l"] = 0.75
    return build("jab", [(1, st, "io"), (3, prep, "io"), (5, mid, "l"), (7, hit, "oo"), (9, push, "l"),
                         (11, ret, "io"), (14, st, "io")])


@act
def cross():
    """Estocada do Glaive (rodada "golpes naturais"): carrega girando quadril e ombro para trás (peito abre, mão do
    glaive recua à bochecha, as duas mãos no bastão, calcanhar de trás no chão); explode: quadril e ombro giram à
    frente ~45 graus, a bacia avança e baixa num passo longo, o calcanhar de trás sobe e gira na bola do pé, o
    joelho de trás entra; a mão esquerda solta o bastão e volta ao queixo e o braço do glaive estica inteiro.
    Segura 2 quadros e recolhe em 2 tempos."""
    st = stance()
    load = stance(hip=V(-0.07, 0, 0.925), pel=(46, 4, 0), chest=(58, 2, 0), head=(16, -4, 0),
                  hand_r=V(-0.10, -0.20, 1.34), elb_r=V(-0.8, -0.6, -0.2), stf=V(1.0, 0, -0.04), lg=0.34,
                  elb_l=V(-0.4, 0.6, -1),
                  foot_l=V(-0.25, 0.16, 0.075), toe_l=V(0.62, 0.55, -0.45), knee_l=V(1, 0.35, -0.1),
                  foot_r=V(0.21, -0.14, 0.075), knee_r=V(1, -0.2, 0.1))
    hit = stance(hip=V(0.23, 0, 0.86), pel=(14, 12, 0), chest=(6, 20, 0), head=(10, 2, 0),
                 hand_r=V(0.80, -0.16, 1.23), elb_r=V(-0.4, -0.6, -0.6), ext_r=0.999, stf=V(1.0, 0, 0.02),
                 hand_l=V(0.22, 0.04, 1.32), elb_l=V(-0.4, 0.6, -0.8), grip_l="spread", wrist_l=(0, -30, 0),
                 foot_r=V(0.55, -0.14, 0.075), knee_r=V(1, -0.1, 0.15),
                 foot_l=V(-0.24, 0.13, 0.13), toe_l=V(0.58, -0.05, -0.81), knee_l=V(1, -0.1, 0.0), lext_l=0.999)
    hold = dict(hit, hand_r=V(0.82, -0.16, 1.22), hip=V(0.24, 0, 0.855))
    r1 = stance(hip=V(0.12, 0, 0.89), pel=(22, 6, 0), chest=(24, 8, 0), head=(12, 0, 0),
                hand_r=V(0.36, -0.22, 1.16), stf=V(0.95, 0, 0.30), hand_l=V(0.26, 0.06, 1.28), grip_l="open",
                wrist_l=(0, -40, 0), foot_r=V(0.46, -0.14, 0.075),
                foot_l=V(-0.24, 0.15, 0.09), toe_l=V(0.62, 0.30, -0.70))
    r2 = stance(hip=V(0.04, 0, 0.93), hand_r=V(0.20, -0.25, 1.08), stf=V(0.82, 0, 0.58), foot_r=V(0.28, -0.14, 0.075))
    load0 = _mixp(st, load, 0.5)
    mid = _mixp(load, hit, 0.55); mid["ext_r"] = 0.8
    return build("cross", [(1, st, "io"), (3, load0, "io"), (5, load, "io"), (7, mid, "l"), (9, hit, "oo"),
                           (11, hold, "l"), (15, r1, "io"), (18, r2, "io"), (21, st, "io")])


@act
def kick_front():
    """Chute frontal (rodada "golpes naturais") com a perna esquerda (de trás): o peso passa para o pé da frente (a
    bacia sobe e avança, o calcanhar de trás sai do chão), o joelho sobe encolhido (câmara), a perna estende
    empurrando o quadril à frente com o tronco inclinando para trás e os braços equilibrando (glaive em pé, mão
    de feitiço aberta para trás), segura, volta à câmara e só então pousa."""
    st = stance()
    shift_ = stance(hip=V(0.04, 0, 0.965), pel=(32, 2, 0), chest=(36, 0, 0),
                    foot_l=V(-0.23, 0.15, 0.12), toe_l=V(0.50, 0.40, -0.77), knee_l=V(1, 0.3, 0.2),
                    hand_r=V(0.12, -0.26, 1.12), stf=V(0.40, 0, 0.92), hand_l=V(0.24, 0.10, 1.22))
    cham = stance(hip=V(0.05, 0, 0.975), pel=(36, -6, 0), chest=(38, -6, 0), head=(14, 2, 0),
                  foot_l=V(0.20, 0.11, 0.56), knee_l=V(1, 0.1, 0.6), toe_l=V(0.35, 0.05, -0.94),
                  foot_r=V(0.21, -0.14, 0.075), knee_r=V(1, -0.2, 0.1),
                  hand_r=V(0.08, -0.27, 1.14), stf=V(0.15, 0, 1.0), hand_l=V(0.12, 0.18, 1.24), elb_l=V(-0.5, 0.6, -0.6))
    ext = stance(hip=V(0.10, 0, 0.965), pel=(38, -12, -8), chest=(40, -17, -14), head=(16, 8, 0),
                 foot_l=V(0.86, 0.06, 0.82), knee_l=V(0.3, 0.1, 1), toe_l=V(0.92, 0.0, 0.40), lext_l=0.999,
                 foot_r=V(0.21, -0.14, 0.075), knee_r=V(1, -0.2, 0.05),
                 hand_r=V(0.00, -0.28, 1.14), stf=V(0.05, 0, 1.0),
                 hand_l=V(-0.16, 0.30, 1.18), elb_l=V(-0.6, 0.6, -0.3), grip_l="spread")
    hold = dict(ext, foot_l=V(0.875, 0.06, 0.83))
    down = _mixp(cham, st, 0.55); down["foot_l"] = V(-0.10, 0.14, 0.24); down["toe_l"] = V(0.45, 0.30, -0.84)
    opening = _mixp(cham, ext, 0.5); opening["lext_l"] = 0.80
    return build("kick_front", [(1, st, "io"), (3, shift_, "io"), (5, cham, "o"), (7, opening, "l"), (9, ext, "oo"),
                                (12, hold, "l"), (14, opening, "io"), (16, cham, "io"), (19, down, "io"), (21, st, "io")])


@act
def kick_round():
    """Chute alto (rodada "golpes naturais") com a perna esquerda: encolhe, o joelho sobe de lado (câmara), o pé de
    apoio gira ~90 graus (calcanhar para o alvo), o quadril vira e o peito abre para a câmera, o tronco tomba para
    trás, a canela chicoteia na altura da cabeça e passa pelo alvo; o glaive gira para trás como contrapeso e a
    mão esquerda vai para trás. Recolhe a câmara e pousa. É o golpe mais alto dela."""
    st = stance()
    coil = stance(hip=V(-0.03, 0, 0.90), pel=(40, 6, 0), chest=(46, 8, 0), head=(14, -2, 0),
                  foot_l=V(-0.24, 0.16, 0.09), toe_l=V(0.55, 0.45, -0.70),
                  knee_r=V(1, -0.3, 0.3), hand_r=V(0.04, -0.28, 1.06), stf=V(0.1, 0, 1.0),
                  hand_l=V(0.22, 0.14, 1.16), elb_l=V(-0.4, 0.6, -0.8))
    cham = stance(hip=V(-0.02, 0, 0.95), pel=(60, -6, -4), chest=(60, -8, -4), head=(16, 0, 0),
                  foot_l=V(0.00, 0.36, 0.64), knee_l=V(0.5, 0.8, 0.5), toe_l=V(0.25, 0.45, -0.85),
                  foot_r=V(0.18, -0.14, 0.075), toe_r=V(0.35, -0.85, -0.40), knee_r=V(0.6, -0.8, 0.1),
                  hand_r=V(-0.10, -0.30, 1.10), elb_r=V(-0.3, -0.8, -0.4), stf=V(-0.45, 0, 0.88),
                  hand_l=V(0.04, 0.32, 1.24), elb_l=V(-0.5, 0.7, -0.4), grip_l="spread")
    ext = stance(hip=V(-0.05, 0, 0.95), pel=(74, -8, -18), chest=(66, -12, -27), head=(18, 6, 0),
                 foot_l=V(0.76, 0.12, 1.50), knee_l=V(0.1, 0.4, 1), toe_l=V(0.7, 0.2, 0.55), lext_l=0.999,
                 foot_r=V(0.16, -0.14, 0.075), toe_r=V(0.05, -0.90, -0.42), knee_r=V(0.3, -1, 0.1),
                 hand_r=V(-0.22, -0.32, 1.00), elb_r=V(-0.2, -0.8, -0.4), stf=V(-0.75, 0, -0.45),
                 hand_l=V(-0.30, 0.36, 1.12), elb_l=V(-0.5, 0.7, -0.2), grip_l="spread")
    hold = dict(ext, foot_l=V(0.74, 0.04, 1.48))
    thru = dict(ext, foot_l=V(0.52, -0.12, 1.20), toe_l=V(0.5, -0.3, 0.45), pel=(62, -6, -10), chest=(56, -8, -16),
                toe_r=V(-0.10, -0.90, -0.42), stf=V(-0.55, 0, -0.75))
    rech = stance(hip=V(-0.03, 0, 0.94), pel=(48, -4, 0), chest=(50, -6, 0), head=(16, 0, 0),
                  foot_l=V(0.02, 0.24, 0.60), knee_l=V(0.6, 0.6, 0.5), toe_l=V(0.3, 0.3, -0.9),
                  foot_r=V(0.18, -0.14, 0.075), toe_r=V(0.6, -0.65, -0.42), knee_r=V(1, -0.5, 0.1),
                  hand_r=V(0.00, -0.28, 1.08), stf=V(0.0, 0, 1.0), hand_l=V(0.14, 0.22, 1.20))
    land = stance(hip=V(-0.02, 0, 0.92), foot_l=V(-0.18, 0.16, 0.12), toe_l=V(0.55, 0.45, -0.70),
                  hand_r=V(0.10, -0.27, 1.06), stf=V(0.5, 0, 0.86))
    sobe = _mixp(coil, cham, 0.6)
    turn = _mixp(cham, ext, 0.4); turn["lext_l"] = 0.75
    whip = _mixp(cham, ext, 0.75); whip["lext_l"] = 0.92
    return build("kick_round", [(1, st, "io"), (3, coil, "io"), (5, sobe, "o"), (7, cham, "l"), (9, turn, "l"),
                                (11, whip, "l"), (13, ext, "oo"), (15, hold, "l"), (17, thru, "io"), (21, rech, "io"),
                                (24, land, "io"), (28, st, "io")])


@act
def hit_high():
    st = stance()
    h = stance(hip=V(-0.07, 0, 0.93), pel=(24, -6, 0), chest=(28, -20, 0), head=(18, -34, 0),
               hand_l=V(0.12, 0.30, 1.40), elb_l=V(-0.6, 0.6, -0.4), grip_l="claw",
               hand_r=V(0.02, -0.30, 1.14), stf=V(0.3, 0, 1.0))
    return build("hit_high", [(1, st, "o"), (3, h, "oo"), (6, dict(h, hip=V(-0.06, 0, 0.93)), "io"), (13, st, "io")])


@act
def hit_low():
    st = stance()
    h = stance(hip=V(-0.06, 0, 0.88), pel=(24, 18, 0), chest=(26, 34, 0), head=(14, 20, 0),
               hand_l=V(0.12, 0.12, 1.00), elb_l=V(-0.6, 0.6, -0.4), grip_l="claw",
               hand_r=V(0.10, -0.26, 0.96), stf=V(0.7, 0, 0.7))
    return build("hit_low", [(1, st, "o"), (3, h, "oo"), (6, dict(h, hip=V(-0.05, 0, 0.89)), "io"), (13, st, "io")])


@act
def block():
    """bastão na vertical à frente, as duas mãos, corpo recuado."""
    st = stance()
    b = stance(hip=V(-0.06, 0, 0.92), pel=(30, -4, 0), chest=(36, -6, 0), head=(14, 6, 0),
               hand_r=V(0.26, -0.20, 1.02), stf=V(0.12, 0, 1.0), lg=0.36, elb_l=V(-0.2, 0.7, -1), elb_r=V(-0.3, -0.7, -1))
    return build("block", [(1, st, "io"), (3, b, "oo"), (7, b, "l")])


@act
def knockdown():
    st = stance()
    hit = stance(hip=V(-0.08, 0, 0.92), pel=(22, -14, 0), chest=(24, -32, 0), head=(16, -40, 0),
                 hand_l=V(0.08, 0.42, 1.48), elb_l=V(-0.6, 0.5, -0.4), grip_l="claw",
                 hand_r=V(0.04, -0.42, 1.36), elb_r=V(-0.6, -0.5, -0.4), stf=V(0.6, 0, 0.8))
    stag = stance(hip=V(-0.14, 0, 0.74), pel=(16, -20, 0), chest=(18, -38, 0), head=(14, -30, 0),
                  hand_l=V(-0.15, 0.50, 1.26), elb_l=V(-0.4, 0.5, -0.6), hand_r=V(-0.12, -0.52, 1.18),
                  elb_r=V(-0.4, -0.5, -0.6), stf=V(0.8, 0, 0.6), grip_l="claw",
                  foot_r=V(0.26, -0.20, 0.075), foot_l=V(-0.22, 0.18, 0.075))
    sit = dict(hip=V(-0.14, 0, 0.24), pel=(10, -30, 0, 8), chest=(12, -50, 0, 10), head=(10, -20, 0, 10),
               hand_l=V(-0.52, 0.40, 0.50), elb_l=V(-0.2, 0.5, -0.4), hand_r=V(-0.46, -0.46, 0.46),
               elb_r=V(-0.2, -0.5, -0.4), stf=V(0.9, 0, 0.4),
               foot_l=V(0.32, 0.20, 0.10), knee_l=V(0.3, 0.1, 1), toe_l=V(0.7, 0.2, 0.2),
               foot_r=V(0.40, -0.22, 0.16), knee_r=V(0.3, -0.1, 1), toe_r=V(0.75, -0.1, 0.2))
    slam = lying_pose(hip=V(-0.10, 0, 0.18), foot_l=V(0.66, 0.18, 0.50), foot_r=V(0.60, -0.22, 0.62),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -60, 0, 30),
                      hand_l=V(-0.58, 0.50, 0.30), hand_r=V(-0.44, -0.55, 0.30), stf=V(1.0, -0.1, 0.25))
    bounce = lying_pose(hip=V(-0.09, 0, 0.21), pel=(0, -78, 0, 16), chest=(0, -74, 0, 20), head=(0, -50, 0, 26),
                        foot_l=V(0.80, 0.16, 0.22), foot_r=V(0.74, -0.22, 0.30))
    lie = lying_pose(hip=V(-0.10, 0, 0.17), foot_l=V(0.84, 0.16, 0.10), foot_r=V(0.76, -0.22, 0.12))
    return build("knockdown", [(1, hit, "io"), (4, dict(hit, hip=V(-0.12, 0, 0.88)), "io"), (8, stag, "i"),
                               (12, sit, "i"), (15, slam, "o"), (19, bounce, "io"), (23, lie, "io"), (31, lie, "l")])


@act
def getup():
    """levanta apoiando o glaive cravado no chão (continua da origem do knockdown)."""
    lie = lying_pose(hip=V(-0.10, 0, 0.17), foot_l=V(0.84, 0.16, 0.10), foot_r=V(0.76, -0.22, 0.12))
    sitp = dict(hip=V(-0.16, 0, 0.22), pel=(10, -40, 0, 8), chest=(14, -26, 0, 10), head=(14, -4, 0, 6),
                hand_l=V(-0.46, 0.36, 0.10), elb_l=V(-0.6, 0.4, 0.2), grip_l="spread",
                hand_r=V(0.10, -0.30, 0.42), elb_r=V(-0.4, -0.6, -0.2), stf=V(0.25, 0, 1.0),
                foot_l=V(0.36, 0.20, 0.08), knee_l=V(0.4, 0.1, 1), toe_l=V(0.85, 0.2, -0.3),
                foot_r=V(0.28, -0.22, 0.08), knee_r=V(0.4, -0.1, 1), toe_r=V(0.85, -0.1, -0.3))
    kneel = dict(sitp, hip=V(-0.10, 0, 0.42), pel=(20, 10, 0), chest=(26, 26, 0), head=(16, -6, 0),
                 hand_r=V(0.16, -0.30, 0.62), stf=V(0.15, 0, 1.0), hand_l=V(0.10, 0.20, 0.55), elb_l=V(-0.3, 0.6, -0.4),
                 foot_l=V(-0.30, 0.20, 0.08), knee_l=V(0.6, 0.3, -0.6), toe_l=V(0.5, 0.3, -0.8),
                 foot_r=V(0.14, -0.22, 0.075), knee_r=V(1, -0.3, 0.6), toe_r=V(0.88, -0.1, -0.47))
    rise = crouch_pose(hip=V(-0.06, 0, 0.66), hand_r=V(0.18, -0.30, 0.86), stf=V(0.2, 0, 1.0),
                       foot_l=V(-0.26, 0.18, 0.075), foot_r=V(0.18, -0.18, 0.075))
    end = stance()
    return build("getup", [(1, lie, "io"), (7, sitp, "io"), (13, kneel, "io"), (19, rise, "io"), (24, stance(hip=V(0.0, 0, 0.91)), "io"),
                           (28, end, "io")], props={"origem_de": "knockdown"})


@act
def victory():
    """gira o glaive sobre a cabeça (hélice) e termina com o bastão em pé, mão esquerda erguida chamando a neve."""
    st = stance()
    up = stance(hip=V(0.0, 0, 0.95), pel=(30, 0, 0), chest=(34, -6, 0), head=(12, -10, 0),
                hand_r=V(0.04, -0.14, 1.86), elb_r=V(0, -1, 0.2), stf=V(1.0, 0, 0.12), stf_n=V(0, 0, 1),
                hand_l=V(0.10, 0.30, 1.10), elb_l=V(-0.4, 0.6, -0.6), grip_l="open",
                foot_l=V(-0.18, 0.15, 0.075), foot_r=V(0.16, -0.14, 0.075))
    keys = [(1, st, "io"), (6, up, "io")]
    for k in range(1, 9):
        a = math.radians(90 * k)
        keys.append((6 + 3 * k, {"stf": V(math.cos(a), math.sin(a) * 0.9, 0.12),
                                 "hand_r": V(0.04 + 0.03 * math.cos(a), -0.14 + 0.03 * math.sin(a), 1.86)}, "l"))
    pose = stance(hip=V(0.0, 0, 0.96), pel=(36, -2, 0), chest=(44, -10, 0), head=(18, -22, 0),
                  hand_r=V(0.18, -0.28, 1.14), elb_r=V(-0.2, -0.8, -0.6), stf=V(0.04, 0, 1.0),
                  hand_l=V(0.16, 0.24, 1.86), elb_l=V(0.0, 0.8, -0.4), grip_l="spread", wrist_l=(0, -30, 0),
                  foot_l=V(-0.16, 0.15, 0.075), foot_r=V(0.18, -0.14, 0.075), ice=1.0, ice_cr=1.12, stf_n=V(0, 1, 0))
    keys += [(34, pose, "io"), (46, pose, "l")]
    return build("victory", keys)


@act
def intro():
    """o gelo cresce sobre a armadura (ossos crys_* de 0,1 a 1), ela ergue a cabeça e assume a guarda."""
    calm = stance(hip=V(0.0, 0, 0.96), pel=(34, 4, 0), chest=(40, 10, 0), head=(16, 30, 0),
                  hand_r=V(0.20, -0.24, 1.02), elb_r=V(-0.2, -0.8, -0.6), stf=V(0.03, 0, 1.0),
                  hand_l=V(0.06, 0.16, 0.92), elb_l=V(-0.2, 0.6, -1), grip_l="open", wrist_l=(0, 0, 0),
                  foot_l=V(-0.10, 0.14, 0.075), foot_r=V(0.10, -0.12, 0.075), ice=0.08)
    rise = dict(calm, head=(14, -6, 0), chest=(38, -4, 0), hand_l=V(0.36, 0.14, 1.40), elb_l=V(-0.2, 0.7, -0.8),
                grip_l="spread", wrist_l=(0, -50, 0), ice=1.06)
    return build("intro", [(1, calm, "l"), (4, calm, "io"), (18, dict(calm, head=(16, 8, 0), ice=0.75), "io"),
                           (24, rise, "o"), (28, dict(rise, ice=1.0), "io"), (36, stance(), "io")])


# ============================================================ agachado
@act
def crouch():
    base = crouch_pose()
    def breath(f, P):
        s = osc(f, 16)
        P = dict(P)
        P["hip"] = P["hip"] + V(0, 0, 0.010 * s)
        c = list(P["chest"]); c[1] += 2.0 * s; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0, 0, 0.012 * s); P["hand_r"] = P["hand_r"] + V(0, 0, 0.010 * s)
        return P
    return build("crouch", [(1, base, "l"), (17, base, "l")], loop=True, offset=breath, props={"loop": True})


@act
def crouch_down():
    return build("crouch_down", [(1, stance(), "io"), (3, crouch_pose(hip=V(-0.03, 0, 0.68)), "o"), (5, crouch_pose(), "io")])


@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.08, 0, 0.52), pel=(28, 14, 0), chest=(34, 14, 0), head=(14, 8, 0),
                      hand_r=V(0.24, -0.22, 0.70), stf=V(0.15, 0, 1.0), lg=0.30, elb_r=V(-0.3, -0.7, -1),
                      elb_l=V(-0.2, 0.7, -1))
    return build("crouch_block", [(1, crouch_pose(), "io"), (3, blk, "o"), (6, blk, "l")])


@act
def crouch_punch():
    """estocada baixa curta com o glaive (alcance longo, rápida)."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.07, 0, 0.53), hand_r=V(0.02, -0.26, 0.80), stf=V(1.0, 0, -0.02), lg=0.28,
                      elb_l=V(-0.3, 0.6, -1))
    hit = crouch_pose(hip=V(0.06, 0, 0.53), pel=(20, 22, 0), chest=(18, 24, 0), head=(12, -12, 0),
                      hand_r=V(0.52, -0.18, 0.78), elb_r=V(-0.4, -0.6, -0.6), ext_r=0.999, stf=V(1.0, 0, -0.10), lg=0.28,
                      foot_r=V(0.34, -0.20, 0.075))
    ant = _mixp(ant, hit, 0.3); ant["hip"] = V(-0.03, 0, 0.53)
    return build("crouch_punch", [(1, c, "io"), (3, ant, "io"), (5, hit, "oo"), (8, hit, "l"),
                                  (11, crouch_pose(hand_r=V(0.26, -0.26, 0.80), stf=V(0.95, 0, 0.2)), "io"), (13, c, "io")])


@act
def crouch_kick():
    """rasteira: apoiada no glaive cravado atrás, a perna esquerda varre o chão à frente."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.06, 0, 0.44), pel=(34, 26, 0), chest=(36, 30, 0),
                      hand_r=V(0.05, -0.30, 0.62), stf=V(-0.15, 0, 1.0), elb_r=V(-0.3, -0.7, -0.6),
                      foot_l=V(-0.22, 0.18, 0.10), knee_l=V(1, 0.3, -0.3), hand_l=V(0.10, 0.28, 0.80))
    sweep = dict(hip=V(0.02, 0.0, 0.36), pel=(36, 30, -4), chest=(38, 34, 0), head=(14, -14, 0),
                 foot_r=V(0.04, -0.24, 0.075), knee_r=V(1, -0.5, 0.6), toe_r=V(0.88, -0.1, -0.47),
                 hand_r=V(0.10, -0.32, 0.56), elb_r=V(-0.3, -0.7, -0.4), stf=V(-0.2, 0, 1.0),
                 hand_l=V(-0.12, 0.34, 0.74), elb_l=V(-0.4, 0.6, -0.4), grip_l="spread", knee_l=V(0, 0.2, 1))
    mid = dict(sweep, foot_l=V(0.55, 0.30, 0.12), toe_l=V(0.6, 0.6, -0.1), knee_l=V(0.3, 0.6, 1), hip=V(0.0, 0, 0.38))
    full = dict(sweep, foot_l=V(1.02, 0.10, 0.09), toe_l=V(1, 0.05, 0.05), lext_l=0.999)
    early = dict(sweep, foot_l=V(0.12, 0.30, 0.12), toe_l=V(0.5, 0.6, -0.4), knee_l=V(0.6, 0.6, 1), hip=V(0.0, 0, 0.40))
    return build("crouch_kick", [(1, c, "io"), (3, ant, "io"), (5, early, "l"), (7, mid, "l"), (9, full, "oo"), (12, full, "l"),
                                 (15, dict(mid, foot_l=V(0.45, 0.25, 0.10)), "io"), (19, c, "io")])


# ============================================================ no ar
@act
def jump():
    st = stance()
    sq = stance(hip=V(-0.05, 0, 0.76), pel=(26, 12, 0), chest=(30, 12, 0), head=(12, 0, 0),
                hand_l=V(0.18, 0.20, 1.00), hand_r=V(0.10, -0.26, 0.92), stf=V(0.7, 0, 0.7))
    take = stance(hip=V(0.0, 0, 1.05), pel=(26, 0, 0), chest=(30, 2, 0), head=(12, -6, 0),
                  foot_l=V(-0.14, 0.14, 0.19), toe_l=V(0.4, 0.1, -0.9), foot_r=V(0.06, -0.14, 0.19), toe_r=V(0.45, -0.1, -0.9),
                  hand_l=V(0.26, 0.18, 1.50), grip_l="spread", hand_r=V(0.16, -0.24, 1.30), stf=V(0.3, 0, 1.0))
    rise = air_pose(foot_l=V(-0.16, 0.15, 0.44), foot_r=V(0.04, -0.14, 0.40), pel=(24, 10, 0), chest=(30, 14, 0))
    top = air_pose()
    fall = air_pose(foot_l=V(-0.12, 0.15, 0.32), foot_r=V(0.06, -0.14, 0.28), pel=(24, 6, 0), chest=(30, 8, 0), head=(12, -6, 0),
                    hand_l=V(0.34, 0.28, 1.30), grip_l="spread", hand_r=V(0.18, -0.26, 1.16), stf=V(0.5, 0, 0.85),
                    knee_l=V(1, 0.1, 0.1), knee_r=V(1, -0.1, 0.1))
    land = air_pose(hip=V(0.0, 0, 0.98), pel=(26, 4, 0), chest=(30, 6, 0), head=(12, -4, 0),
                    foot_l=V(-0.20, 0.16, 0.10), toe_l=V(0.6, 0.15, -0.8), foot_r=V(0.12, -0.16, 0.09), toe_r=V(0.65, -0.1, -0.75),
                    knee_l=V(1, 0.15, 0), knee_r=V(1, -0.2, 0), hand_l=V(0.30, 0.10, 1.26), hand_r=V(0.16, -0.26, 1.08),
                    stf=V(0.7, 0, 0.7))
    return build("jump", [(1, st, "io"), (3, sq, "io"), (5, take, "o"), (9, rise, "o"), (13, top, "o"), (19, top, "l"),
                          (23, fall, "io"), (27, land, "io")], props={"chao": "livre"})


@act
def jump_kick():
    a = air_pose()
    ch = air_pose(pel=(30, 4, 0), chest=(32, 0, 0), head=(12, -8, 0),
                  foot_l=V(0.10, 0.14, 0.62), knee_l=V(1, 0, 0.6), toe_l=V(0.6, 0.1, -0.7),
                  hand_l=V(0.06, 0.30, 1.30), hand_r=V(0.10, -0.26, 1.16), stf=V(0.0, 0, 1.0))
    ext = air_pose(pel=(36, -12, 0), chest=(38, -18, 0), head=(14, -4, 0),
                   foot_l=V(0.82, 0.06, 0.42), knee_l=V(0.4, 0, 1), toe_l=V(0.8, 0.0, -0.45), lext_l=0.999,
                   foot_r=V(0.00, -0.14, 0.58), knee_r=V(1, -0.1, 0.5),
                   hand_l=V(-0.20, 0.34, 1.22), elb_l=V(0, 0.4, -1), grip_l="spread",
                   hand_r=V(0.02, -0.28, 1.20), stf=V(-0.35, 0, 1.0))
    return build("jump_kick", [(1, a, "io"), (3, ch, "io"), (5, dict(ext, foot_l=V(0.5, 0.1, 0.48)), "o"),
                               (7, ext, "oo"), (15, ext, "l")], props={"chao": "livre"})


@act
def jump_punch():
    """golpe descendente do glaive no ar (corte de cima para baixo à frente)."""
    a = air_pose()
    ant = air_pose(chest=(30, 6, 0), hand_r=V(0.00, -0.22, 1.62), elb_r=V(-0.2, -0.8, 0.3), stf=V(-0.55, 0, 0.85),
                   lg=-0.22, elb_l=V(-0.3, 0.6, -0.4))
    hit = air_pose(pel=(28, 22, 0), chest=(30, 34, 0), head=(14, 4, 0),
                   hand_r=V(0.50, -0.20, 1.04), elb_r=V(-0.4, -0.6, -0.6), ext_r=0.999, stf=V(0.9, 0, -0.55), lg=-0.20)
    ant = _mixp(a, ant, 0.6)
    mid = _mixp(ant, hit, 0.45); mid["ext_r"] = 0.8
    return build("jump_punch", [(1, a, "io"), (3, ant, "io"), (5, mid, "l"), (7, hit, "oo"), (11, hit, "l")],
                 props={"chao": "livre"})


# ============================================================ especial
SPECIAL_LANCAR = 13          # frame da action (30 fps) em que a lâmina crava no chão
@act
def special():
    """COROA DE GELO: ergue o glaive com a lâmina para baixo e crava no chão à frente; o gelo se espalha e um pilar
    irrompe adiante (FX). Os cristais do corpo pulsam (ice 1,15) no impacto."""
    st = stance()
    lift = stance(hip=V(-0.04, 0, 0.97), pel=(32, -4, 0), chest=(38, -10, 0), head=(12, -12, 0),
                  hand_r=V(0.10, -0.18, 1.72), elb_r=V(-0.2, -0.8, 0.4), stf=V(0.30, 0, -1.0), lg=-0.26,
                  elb_l=V(-0.3, 0.6, 0.2), foot_l=V(-0.24, 0.16, 0.075))
    plant = stance(hip=V(0.14, 0, 0.74), pel=(30, 18, 0), chest=(34, 32, 0), head=(14, 0, 0),
                   hand_r=V(0.50, -0.20, 0.915), elb_r=V(-0.4, -0.6, -0.4), stf=V(0.46, 0, -1.0), lg=-0.28,
                   foot_r=V(0.42, -0.16, 0.075), knee_r=V(1, -0.2, 0.3), foot_l=V(-0.30, 0.16, 0.075),
                   toe_l=V(0.5, 0.6, -0.5), knee_l=V(1, 0.4, 0.2), ice=1.15)
    keys = [(1, st, "io"), (5, dict(lift, hip=V(-0.03, 0, 0.95)), "io"), (9, lift, "io"),
            (SPECIAL_LANCAR, plant, "i"), (16, dict(plant, ice=1.08), "o"), (24, dict(plant, ice=1.0), "l"),
            (29, stance(hip=V(0.04, 0, 0.90), hand_r=V(0.22, -0.24, 1.10), stf=V(0.6, 0, 0.8)), "io"),
            (35, st, "io")]
    return build("special", keys, props={"evento": {"lancar": (SPECIAL_LANCAR - 1) // 2}})


names = ONLY or list(ACTS)
made = {}
for n in names:
    made[n] = ACTS[n]()
arm.animation_data.action = None


# relatório: alcance de mãos/pés e da ponta do glaive à frente da bacia do 1o quadro
def tip_world(f):
    pb = arm.pose.bones["hand_r"]
    M = pb.matrix @ arm.data.bones["hand_r"].matrix_local.inverted()
    return M @ (G0 + S0 * U_TIP), M @ (G0 + S0 * U_BUTT), M @ G0


def report(name):
    a = bpy.data.actions[name]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    sc = bpy.context.scene; n = int(a.frame_range[1])
    sc.frame_set(1); p0 = arm.pose.bones["pelvis"].head.copy()
    rows = []
    for f in range(1, n + 1, 2):
        sc.frame_set(f)
        r = {}
        for b in ("hand_l", "hand_r", "foot_l", "foot_r"):
            pb = arm.pose.bones[b]; m = (pb.head + pb.tail) / 2
            r[b] = (-(m.y - p0.y), m.z)
        tip, butt, grip = tip_world(f)
        r["tip"] = (-(tip.y - p0.y), tip.z); r["butt_z"] = butt.z
        r["tipz"] = tip.z
        rows.append(r)
    best = {b: max(range(len(rows)), key=lambda i: rows[i][b][0]) for b in ("hand_l", "hand_r", "foot_l", "foot_r", "tip")}
    s = " ".join("%s=%.2f@%d" % (b, rows[i][b][0], i) for b, i in best.items())
    i = best["tip"]
    if name == "special":
        for k, r in enumerate(rows): print("  special q%d ponta f=%.2f z=%.2f mao_r f=%.2f z=%.2f" % (k, r["tip"][0], r["tipz"], r["hand_r"][0], r["hand_r"][1]))
    print("ALCANCE %-12s %s | ponta-mao_r no pico da ponta: %.2f m (altura ponta %.2f) | pe do bastao min z %.2f" % (
        name, s, rows[i]["tip"][0] - rows[i]["hand_r"][0], rows[i]["tip"][1], min(r["butt_z"] for r in rows)))


for n in made:
    report(n)
arm.animation_data.action = None
tmp = BL + ".tmp.blend"
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
os.replace(tmp, BL)
print("SALVO", BL, sorted(a.name for a in bpy.data.actions))
