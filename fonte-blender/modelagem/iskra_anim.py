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
OUT = "/home/ruina/work/out/iskra/"
BL = os.environ.get("ISKRA_BL", OUT + "anim.blend")   # (18/12) blend alternativo para testes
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
VEU = [n for n in ORDER if n.startswith("veu_")]
LEN0 = {b.name: (b.tail_local - b.head_local).length for b in BN}
GJ = json.load(open(OUT + "cajado.json"))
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
    arm.data.bones[_n].inherit_scale = "NONE"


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
    for n in SMEAR:                       # (18/12) smear estilo jogo de luta: estica o osso só no quadro de passagem
        pb = arm.pose.bones[n]; pb.scale = (1.0, float(P.get("sc_" + n, 1.0)), 1.0)
        pb.keyframe_insert("scale", frame=frame, group=n)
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
# ============================================================ (18/12) PADRÃO "JOGO DE LUTA" — piloto na Iskra
# Regras (pensadas para a tela, câmera quase de perfil):
#  - guarda de lutadora: base larga, joelhos dobrados, mãos na altura do queixo, peito a 3/4;
#  - todo golpe tem CARGA (peso atrás) -> IMPACTO (linha reta do pé de trás à mão/pé, tronco entregue ao golpe,
#    mão livre no queixo; segura 2 sprites) -> VOLTA pela mesma linha;
#  - golpes fortes andam: passo do pé da frente e a bacia vai junto (o direto alcança mais que o jab);
#  - joelhos e cotovelos dos membros que golpeiam dobram NO PLANO DA TELA (polo com componente lateral ~0):
#    nada de canela dobrando para dentro da tela, que na projeção parece perna quebrada;
#  - chute frontal com a perna da FRENTE (perto da câmera): a raiz da perna fica à vista;
#  - chute alto com a perna de trás e o quadril virando por completo (de lado), tronco deitando para trás
#    para equilibrar, pé de apoio girando no chão.
def stance(**kw):
    P = dict(hip=V(0.0, 0.0, 0.89), pel=(30, 4, 0), chest=(36, 8, 0), head=(16, 2, 0),
             hand_r=V(0.18, -0.22, 1.12), elb_r=V(-0.3, -0.6, -1), stf=V(0.62, 0, 0.78),
             hand_l=V(0.30, 0.06, 1.30), elb_l=V(-0.3, 0.4, -1), grip_l="open", wrist_l=(0, -62, 0),
             foot_l=V(-0.30, 0.14, 0.075), knee_l=V(1, 0.25, 0.1), toe_l=V(0.60, 0.50, -0.45),
             foot_r=V(0.22, -0.12, 0.075), knee_r=V(1, -0.10, 0.1), toe_r=V(0.90, -0.15, -0.45),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), veu=0.0,
             **{"sc_" + n: 1.0 for n in ("upperarm_l", "lowerarm_l", "upperarm_r", "lowerarm_r", "thigh_l", "calf_l", "thigh_r", "calf_r")})
    P.update(kw); return P


def crouch_pose(**kw):
    P = dict(hip=V(-0.03, 0.0, 0.55), pel=(28, 26, 0), chest=(34, 30, 0), head=(12, -22, 0),
             hand_r=V(0.22, -0.26, 0.80), elb_r=V(-0.3, -0.6, -1), stf=V(0.90, 0, 0.42),
             hand_l=V(0.34, 0.04, 0.94), elb_l=V(-0.2, 0.6, -1), grip_l="spread", wrist_l=(0, -40, 0),
             foot_l=V(-0.32, 0.16, 0.075), knee_l=V(1, 0.15, -0.15), toe_l=V(0.62, 0.45, -0.60),
             foot_r=V(0.30, -0.16, 0.075), knee_r=V(1, -0.10, 0.35), toe_r=V(0.9, -0.15, -0.45),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), veu=0.0)
    P.update(kw); return P


def air_pose(**kw):
    P = dict(vlag=0.35, hip=V(0.0, 0.0, 1.00), pel=(24, 16, 0), chest=(30, 20, 0), head=(12, -14, 0),
             hand_r=V(0.16, -0.26, 1.10), elb_r=V(-0.3, -0.6, -1), stf=V(0.30, 0, 1.0),
             hand_l=V(0.26, 0.10, 1.20), elb_l=V(-0.2, 0.6, -1), grip_l="open", wrist_l=(0, -30, 0),
             foot_l=V(-0.18, 0.15, 0.70), knee_l=V(1, 0.15, 0.6), toe_l=V(0.1, 0.1, -1.0),
             foot_r=V(-0.02, -0.14, 0.62), knee_r=V(1, -0.1, 0.6), toe_r=V(0.2, -0.1, -0.98),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), veu=0.0)
    P.update(kw); return P


def lying_pose(**kw):
    """deitada de costas (cabeça para trás), glaive no chão ao longo do corpo."""
    P = dict(hip=V(-0.05, 0.0, 0.17), pel=(0, -86, 0, 18), chest=(0, -88, 0, 22), head=(0, -70, 0, 30),
             hand_l=V(-0.55, 0.42, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.30, -0.50, 0.11), elb_r=V(0, -0.6, -0.4),
             stf=V(1.0, -0.12, -0.04), grip_l="claw",
             foot_l=V(0.88, 0.16, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.25, 0.9),
             foot_r=V(0.80, -0.22, 0.12), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), veu=0.0)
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
        P["hip"] = P["hip"] + V(0.006 * c, 0, 0.020 * s)          # (18/12) balanço de lutadora nos joelhos
        ch = list(P["chest"]); ch[1] += 2.0 * s; P["chest"] = tuple(ch)
        P["hand_r"] = P["hand_r"] + V(0.006 * c, 0, 0.012 * s)
        P["stf"] = (P["stf"] + V(0, 0, 0.05 * c)).normalized()
        P["hand_l"] = P["hand_l"] + V(0.012 * c, 0, 0.016 * s)
        P["vsw"] = 0.5 * osc(f, 24, 0.4)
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
        P["vlag"] = 0.20 * sign; P["vsw"] = 0.4 * math.sin(4 * math.pi * ph)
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
    """Palma rápida (padrão jogo de luta): mão de feitiço sai da guarda alta em linha reta até o queixo do oponente,
    o ombro esquerdo entrega, a bacia avança um palmo e o pé da frente desliza; o cajado sobe para proteger o queixo."""
    st = stance()
    prep = stance(hip=V(-0.03, 0, 0.88), pel=(24, 2, 0), chest=(26, 4, 0),
                  hand_l=V(0.22, 0.10, 1.30), elb_l=V(-0.6, 0.4, -0.6), wrist_l=(0, -40, 0), vsw=-0.3)
    hit = stance(hip=V(0.12, 0, 0.85), pel=(36, 12, 0), chest=(56, 24, 0), head=(18, 16, 0),
                 hand_l=V(0.95, 0.02, 1.30), elb_l=V(-0.3, 0.15, -1), ext_l=0.99, wrist_l=(0, -88, 0), clav_l=(-14, 0, 0),
                 hand_r=V(0.20, -0.22, 1.24), stf=V(0.45, 0, 0.89),
                 foot_r=V(0.32, -0.12, 0.075), knee_r=V(1, -0.05, 0.15),
                 foot_l=V(-0.26, 0.14, 0.10), toe_l=V(0.60, 0.40, -0.68), vlag=0.25, vsw=0.3)
    mid = _mixp(prep, hit, 0.5)
    mid.update(hand_l=V(0.62, 0.05, 1.31), elb_l=V(-0.4, 0.25, -1), ext_l=0.997, wrist_l=(0, -70, 0),
               foot_r=V(0.27, -0.12, 0.09), sc_lowerarm_l=1.28, sc_upperarm_l=1.10)
    hold = dict(hit, hand_l=V(0.91, 0.02, 1.31), hip=V(0.11, 0, 0.856), chest=(54, 20, 0), vlag=0.15)
    ret = _mixp(hold, st, 0.5); ret.update(hand_l=V(0.56, 0.06, 1.31), elb_l=V(-0.4, 0.3, -1))
    ret2 = _mixp(ret, st, 0.65)
    return build("jab", [(1, st, "io"), (3, prep, "io"), (5, mid, "l"), (7, hit, "oo"), (9, hold, "l"),
                         (11, ret, "io"), (13, ret2, "io"), (14, dict(st, vsw=0.2), "io")])


@act
def cross():
    """Estocada do cajado (padrão jogo de luta): carrega com as duas mãos no cajado, peso atrás e quadril girado
    para trás; explode num passo largo do pé da frente, a bacia desce e avança, o tronco entrega ~25°, o pé de trás
    gira na ponta e o calcanhar sobe; o cajado sai reto na altura da cabeça do oponente. Alcança bem mais que o jab."""
    st = stance()
    load = stance(hip=V(-0.08, 0, 0.90), pel=(44, -2, 0), chest=(56, -6, 0), head=(14, 0, 0),
                  hand_r=V(-0.04, -0.20, 1.22), elb_r=V(-0.6, -0.5, -0.4), stf=V(0.98, 0, 0.20), lg=-0.32,
                  elb_l=V(-0.3, 0.5, -0.6), knee_l=V(1, 0.2, 0.2), vsw=-0.4)
    hit = stance(hip=V(0.30, 0, 0.80), pel=(10, 18, 0), chest=(2, 32, 0), head=(12, 14, 0),
                 hand_r=V(0.92, -0.14, 1.26), elb_r=V(-0.4, -0.3, -0.8), ext_r=0.999, stf=V(1.0, 0, 0.02), lg=-0.30,
                 elb_l=V(-0.4, 0.4, -0.8),
                 foot_r=V(0.64, -0.13, 0.075), knee_r=V(1, -0.05, 0.2),
                 foot_l=V(-0.20, 0.12, 0.13), toe_l=V(0.58, -0.05, -0.81), knee_l=V(1, 0.0, 0.0), lext_l=0.999,
                 vlag=0.40)
    hold = dict(hit, hand_r=V(0.88, -0.14, 1.27), hip=V(0.28, 0, 0.81), chest=(4, 28, 0), vlag=0.30)
    mid = _mixp(load, hit, 0.45)
    mid.update(hand_r=V(0.40, -0.18, 1.26), stf=V(1.0, 0, 0.10), foot_r=V(0.44, -0.13, 0.10), vlag=0.25,
               sc_lowerarm_r=1.25)
    r1 = _mixp(hold, st, 0.45); r1.update(foot_r=V(0.40, -0.13, 0.075))
    r2 = _mixp(hold, st, 0.80)
    return build("cross", [(1, st, "io"), (3, _mixp(st, load, 0.5), "io"), (5, load, "io"), (7, mid, "l"),
                           (9, hit, "oo"), (11, hold, "l"), (15, r1, "io"), (19, r2, "io"), (22, dict(st, vsw=0.15), "io")])


@act
def kick_front():
    """Chute de empurrão com a perna da FRENTE (padrão jogo de luta): o peso vai para a perna de trás, o joelho
    sobe à frente (câmara, canela pendurada no plano da tela), o quadril empurra e a sola sai reta na altura da
    barriga do oponente; tronco inclina para trás, mão de feitiço no queixo, cajado atrás como contrapeso."""
    st = stance()
    shift_ = stance(hip=V(-0.06, 0, 0.885), pel=(26, 0, 0), chest=(30, -2, 0),
                    foot_r=V(0.20, -0.12, 0.10), toe_r=V(0.80, -0.1, -0.6), vsw=-0.3)
    cham = stance(hip=V(-0.05, 0, 0.90), pel=(20, -8, 0), chest=(24, -12, 0), head=(14, 6, 0),
                  foot_r=V(0.16, -0.12, 0.68), knee_r=V(0.4, 0, 1), toe_r=V(0.50, 0, -0.85),
                  foot_l=V(-0.24, 0.14, 0.075), knee_l=V(1, 0.1, 0.25),
                  hand_l=V(0.26, 0.08, 1.30), hand_r=V(0.10, -0.24, 1.18), stf=V(0.40, 0, 0.92))
    ext = stance(hip=V(0.06, 0, 0.885), pel=(18, -20, 0), chest=(22, -28, 0), head=(14, 14, 0),
                 foot_r=V(0.90, -0.10, 0.98), knee_r=V(0.2, 0, 1), toe_r=V(0.20, 0, 0.98), lext_r=0.999,
                 foot_l=V(-0.17, 0.14, 0.075), knee_l=V(1, 0.1, 0.25),
                 hand_l=V(0.18, 0.10, 1.28), hand_r=V(-0.02, -0.24, 1.14), stf=V(-0.20, 0, 0.98), vlag=0.25)
    hold = dict(ext, foot_r=V(0.87, -0.10, 0.80))
    opening = _mixp(cham, ext, 0.5)
    opening.update(foot_r=V(0.56, -0.12, 0.86), knee_r=V(0.4, 0, 1), toe_r=V(0.50, 0, 0.3), sc_calf_r=1.25)
    hold = dict(ext, foot_r=V(0.87, -0.10, 0.96), chest=(22, -25, 0))
    down = _mixp(cham, st, 0.6); down.update(foot_r=V(0.22, -0.12, 0.22), toe_r=V(0.6, -0.1, -0.8))
    return build("kick_front", [(1, st, "io"), (3, shift_, "io"), (7, cham, "o"), (9, opening, "l"), (11, ext, "oo"),
                                (13, hold, "l"), (15, dict(opening, vlag=0.2, sc_calf_r=1.0), "io"), (17, cham, "io"), (19, down, "io"),
                                (22, dict(st, vsw=0.2), "io")])


@act
def kick_round():
    """Chute alto com a perna de trás (padrão jogo de luta): o peso passa para a perna da frente, o joelho sobe alto
    à frente (canela pendurada, no plano da tela), o pé de apoio gira com o calcanhar para o alvo, o quadril vira por
    completo (de lado) e o tronco deita para trás; a canela estala na altura da cabeça e volta pela câmara."""
    st = stance()
    coil = stance(hip=V(-0.04, 0, 0.84), pel=(14, 8, 0), chest=(12, 12, 0), head=(14, 6, 0),
                  foot_l=V(-0.27, 0.14, 0.11), toe_l=V(0.55, 0.40, -0.73), knee_r=V(1, -0.2, 0.25), veu=0.1)
    cham = stance(hip=V(0.16, 0, 0.88), pel=(58, -4, -6), chest=(54, -8, -10), head=(20, 2, 0),
                  foot_l=V(0.34, 0.0, 0.86), knee_l=V(0.3, 0, 1), toe_l=V(0.30, 0, -0.90),
                  foot_r=V(0.22, -0.12, 0.075), toe_r=V(0.20, -0.90, -0.40), knee_r=V(0.7, -0.4, 0.2),
                  hand_l=V(0.14, 0.10, 1.32), hand_r=V(0.12, -0.28, 1.20), stf=V(0.30, 0, 0.95), veu=0.08)
    ext = stance(hip=V(0.19, 0, 0.885), pel=(66, -6, -16), chest=(60, -10, -24), head=(24, 10, 0),
                 foot_l=V(0.94, 0.0, 1.50), knee_l=V(-0.1, 0, 1), toe_l=V(0.70, 0, 0.60), lext_l=0.999,
                 foot_r=V(0.22, -0.12, 0.075), toe_r=V(-0.10, -0.95, -0.40), knee_r=V(0.6, -0.6, 0.15),
                 hand_l=V(0.04, 0.06, 1.30), hand_r=V(-0.18, -0.28, 1.00), stf=V(-0.30, 0, 0.95),
                 veu=0.15, vlag=0.3)
    hold = dict(ext, foot_l=V(0.90, 0.0, 1.47), chest=(60, -10, -21), veu=0.18)
    turn = _mixp(cham, ext, 0.35)
    turn.update(foot_l=V(0.60, 0.0, 1.18), knee_l=V(0.2, 0, 1), toe_l=V(0.50, 0, -0.20))
    whip = _mixp(cham, ext, 0.7)
    whip.update(foot_l=V(0.86, 0.0, 1.48), knee_l=V(0.0, 0, 1), toe_l=V(0.70, 0, 0.40), sc_calf_l=1.28, sc_thigh_l=1.08)
    thru = dict(ext, foot_l=V(0.78, 0.0, 1.16), toe_l=V(0.60, 0, 0.20), pel=(60, -4, -10), chest=(54, -6, -18), veu=0.15)
    rech = _mixp(cham, st, 0.25); rech.update(hip=V(0.15, 0, 0.87), foot_l=V(0.20, 0.04, 0.50), knee_l=V(1, 0, 0.3), toe_l=V(0.3, 0, -0.9), vsw=-0.4)
    land = stance(hip=V(-0.02, 0, 0.85), pel=(30, 10, 0), chest=(36, 16, 0),            # pousa e acomoda o peso
                  foot_l=V(-0.30, 0.14, 0.075), veu=0.1, vsw=0.4)
    pousa = _mixp(rech, land, 0.55); pousa.update(foot_l=V(-0.10, 0.14, 0.12), hip=V(0.08, 0, 0.86))   # o pé desce antes da bacia voltar
    return build("kick_round", [(1, st, "io"), (5, coil, "io"), (7, cham, "o"), (9, turn, "l"), (11, whip, "l"),
                                (13, ext, "oo"), (15, hold, "l"), (17, thru, "io"), (21, rech, "io"), (23, pousa, "io"), (25, land, "io"),
                                (30, dict(st, vsw=-0.15), "io")])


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
    """ergue o cajado bem alto com a mão direita, abre a mão esquerda para o lado; as tiras do véu se abrem como
    asas e ficam abertas (o pó dourado sobe no FX coro_lancamento, opcional)."""
    st = stance()
    gather = stance(hip=V(0.0, 0, 0.92), pel=(24, 4, 0), chest=(28, 10, 0), head=(12, 18, 0),
                    hand_r=V(0.16, -0.22, 0.98), stf=V(0.05, 0, 1.0), hand_l=V(0.18, 0.12, 1.08),
                    elb_l=V(-0.3, 0.6, -1), grip_l="open", wrist_l=(0, -20, 0), veu=0.1)
    up = stance(hip=V(0.0, 0, 0.96), pel=(26, -2, 0), chest=(30, -12, 0), head=(12, -24, 0),
                hand_r=V(0.10, -0.20, 1.84), elb_r=V(-0.1, -1, 0.1), stf=V(0.08, 0, 1.0),
                hand_l=V(-0.04, 0.50, 1.36), elb_l=V(-0.3, 0.6, -0.6), grip_l="spread", wrist_l=(0, 20, 0),
                foot_l=V(-0.16, 0.15, 0.075), foot_r=V(0.16, -0.13, 0.075), veu=1.0)
    keys = [(1, st, "io"), (8, gather, "io"), (16, dict(up, veu=0.75), "o"), (22, up, "io"),
            (34, dict(up, hip=V(0.0, 0, 0.97), veu=0.95), "io"), (46, up, "io")]
    return build("victory", keys)


@act
def intro():
    """ajoelhada com a cabeça baixa e o cajado em pé ao lado, o véu aberto pelo chão; levanta devagar e as tiras
    assentam (balançam e se fecham) até a guarda."""
    kneel = stance(hip=V(-0.06, 0, 0.47), pel=(20, 14, 0), chest=(24, 30, 0), head=(10, 38, 0),
                   hand_r=V(0.22, -0.24, 0.80), elb_r=V(-0.3, -0.7, -1), stf=V(0.02, 0, 1.0),
                   hand_l=V(0.20, 0.12, 0.66), elb_l=V(-0.3, 0.6, -1), grip_l="open", wrist_l=(0, 0, 0),
                   foot_r=V(0.24, -0.14, 0.075), knee_r=V(1, -0.1, 0.3), toe_r=V(0.9, -0.15, -0.45),
                   foot_l=V(-0.34, 0.15, 0.06), knee_l=V(0.9, 0.1, -0.5), toe_l=V(-0.2, 0.1, -1.0), veu=0.55)
    mid = stance(hip=V(-0.02, 0, 0.74), pel=(22, 10, 0), chest=(26, 14, 0), head=(10, 14, 0),
                 hand_r=V(0.22, -0.24, 0.96), stf=V(0.08, 0, 1.0), hand_l=V(0.26, 0.10, 0.98), grip_l="open",
                 wrist_l=(0, -30, 0), foot_l=V(-0.22, 0.15, 0.075), veu=0.35, vlag=-0.1)
    return build("intro", [(1, kneel, "l"), (6, kneel, "io"), (12, dict(kneel, head=(10, 20, 0)), "io"),
                           (20, mid, "io"), (26, stance(veu=0.18, vsw=-0.6), "io"), (31, stance(vsw=0.5), "io"),
                           (36, stance(vsw=-0.2), "io"), (40, stance(), "io")])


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
    """(18/12) estocada baixa: o corpo enrola, a bacia avança e o peito abre para empurrar o glaive."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.08, 0, 0.54), pel=(40, 24, 0), chest=(48, 26, 0), head=(14, -16, 0),
                      hand_r=V(0.04, -0.26, 0.80), stf=V(1.0, 0, -0.02), lg=0.28, elb_l=V(-0.3, 0.6, -1))
    hit = crouch_pose(hip=V(0.10, 0, 0.52), pel=(14, 26, 0), chest=(6, 34, 0), head=(12, -6, 0),
                      hand_r=V(0.60, -0.18, 0.78), elb_r=V(-0.4, -0.6, -0.6), ext_r=0.999, stf=V(1.0, 0, -0.10), lg=0.28,
                      foot_r=V(0.40, -0.16, 0.075), toe_l=V(0.55, 0.0, -0.83))
    mid = _mixp(ant, hit, 0.5); mid.update(hand_r=V(0.34, -0.20, 0.79), sc_lowerarm_r=1.22)
    hold = dict(hit, hand_r=V(0.56, -0.18, 0.78), hip=V(0.08, 0, 0.525), chest=(8, 32, 0))
    back = crouch_pose(hand_r=V(0.28, -0.26, 0.80), stf=V(0.95, 0, 0.2), foot_r=V(0.36, -0.16, 0.075))
    return build("crouch_punch", [(1, c, "io"), (3, ant, "io"), (5, mid, "l"), (7, hit, "oo"), (9, hold, "l"),
                                  (11, back, "io"), (13, c, "io")])


@act
def crouch_kick():
    """(18/12) rasteira: afunda, apoia no glaive cravado atrás e a perna varre o chão; o tronco vai para o lado oposto."""
    c = crouch_pose()
    ant = crouch_pose(hip=V(-0.06, 0, 0.44), pel=(34, 26, 0), chest=(36, 30, 0),
                      hand_r=V(0.05, -0.30, 0.62), stf=V(-0.15, 0, 1.0), elb_r=V(-0.3, -0.7, -0.6),
                      foot_l=V(-0.22, 0.16, 0.10), knee_l=V(1, 0.15, -0.3), hand_l=V(0.10, 0.28, 0.80))
    sweep = dict(hip=V(-0.02, 0.0, 0.36), pel=(36, 30, -4), chest=(38, 40, 0), head=(14, -20, 0),
                 foot_r=V(0.04, -0.24, 0.075), knee_r=V(1, -0.2, 0.6), toe_r=V(0.88, -0.1, -0.47),
                 hand_r=V(0.06, -0.32, 0.56), elb_r=V(-0.3, -0.7, -0.4), stf=V(-0.25, 0, 1.0),
                 hand_l=V(-0.14, 0.34, 0.74), elb_l=V(-0.4, 0.6, -0.4), grip_l="spread", knee_l=V(0, 0.1, 1))
    early = dict(sweep, foot_l=V(0.14, 0.24, 0.12), toe_l=V(0.5, 0.5, -0.4), knee_l=V(0.6, 0.3, 1), hip=V(-0.01, 0, 0.40))
    mid = dict(sweep, foot_l=V(0.58, 0.20, 0.11), toe_l=V(0.7, 0.4, -0.1), knee_l=V(0.3, 0.2, 1), hip=V(-0.02, 0, 0.38),
               sc_calf_l=1.22)
    full = dict(sweep, foot_l=V(1.06, 0.08, 0.09), toe_l=V(1, 0.05, 0.05), lext_l=0.999)
    hold = dict(full, foot_l=V(1.02, 0.08, 0.09))
    return build("crouch_kick", [(1, c, "io"), (3, ant, "io"), (5, early, "l"), (7, mid, "l"), (9, full, "oo"), (12, hold, "l"),
                                 (15, dict(mid, foot_l=V(0.45, 0.20, 0.10), sc_calf_l=1.0), "io"), (19, c, "io")])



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
    """(18/12) chute no ar em diagonal para baixo: a outra perna recolhe o joelho e o tronco inclina para trás."""
    a = air_pose()
    ch = air_pose(pel=(30, 4, 0), chest=(32, 0, 0), head=(12, -8, 0),
                  foot_l=V(0.12, 0.10, 0.66), knee_l=V(1, 0, 0.6), toe_l=V(0.6, 0.1, -0.7),
                  foot_r=V(0.04, -0.14, 0.74), knee_r=V(1, -0.05, 0.8),
                  hand_l=V(0.06, 0.30, 1.30), hand_r=V(0.10, -0.26, 1.16), stf=V(0.0, 0, 1.0))
    ext = air_pose(pel=(36, -16, 0), chest=(38, -24, 0), head=(14, 0, 0),
                   foot_l=V(0.86, 0.04, 0.44), knee_l=V(0.4, 0, 1), toe_l=V(0.8, 0.0, -0.45), lext_l=0.999,
                   foot_r=V(0.06, -0.14, 0.76), knee_r=V(1, -0.05, 0.8),
                   hand_l=V(-0.22, 0.34, 1.24), elb_l=V(0, 0.4, -1), grip_l="spread",
                   hand_r=V(0.02, -0.28, 1.22), stf=V(-0.35, 0, 1.0))
    mid = dict(_mixp(ch, ext, 0.5), foot_l=V(0.50, 0.06, 0.64), knee_l=V(0.6, 0, 1), toe_l=V(0.8, 0, -0.3), sc_calf_l=1.22, sc_thigh_l=1.05)
    hold = dict(ext, foot_l=V(0.82, 0.04, 0.45))
    return build("jump_kick", [(1, a, "io"), (3, ch, "io"), (5, mid, "o"), (7, ext, "oo"), (9, hold, "l"), (15, hold, "l")],
                 props={"chao": "livre"})


@act
def jump_punch():
    """(18/12) golpe descendente no ar: pernas recolhidas, o peito mergulha junto e o glaive corta para baixo e à frente."""
    tuck = dict(foot_l=V(-0.06, 0.15, 0.78), knee_l=V(1, 0.1, 0.7), foot_r=V(0.10, -0.14, 0.72), knee_r=V(1, -0.1, 0.7))
    a = air_pose()
    ant = air_pose(chest=(30, 2, 0), head=(12, -10, 0), hand_r=V(0.00, -0.22, 1.62), elb_r=V(-0.2, -0.8, 0.3),
                   stf=V(-0.55, 0, 0.85), lg=-0.22, elb_l=V(-0.3, 0.6, -0.4), **tuck)
    hit = air_pose(hip=V(0.06, 0, 0.98), pel=(28, 26, 0), chest=(30, 40, 0), head=(14, 10, 0),
                   hand_r=V(0.54, -0.20, 1.02), elb_r=V(-0.4, -0.6, -0.6), ext_r=0.999, stf=V(0.9, 0, -0.60), lg=-0.20, **tuck)
    ant = _mixp(a, ant, 0.7)
    mid = _mixp(ant, hit, 0.45)
    mid.update(hand_r=V(0.28, -0.22, 1.36), stf=V(0.45, 0, 0.89), sc_lowerarm_r=1.2)
    hold = dict(hit, hand_r=V(0.51, -0.20, 1.04), chest=(30, 37, 0))
    return build("jump_punch", [(1, a, "io"), (3, ant, "io"), (5, mid, "l"), (7, hit, "oo"), (9, hold, "l"), (11, hold, "l")],
                 props={"chao": "livre"})



# ============================================================ especial
SPECIAL_LANCAR = 13          # frame da action (30 fps) em que o pé do cajado bate no chão (o véu se abre)
@act
def special():
    """CORO DOS ANCESTRAIS: recolhe o cajado na vertical com as duas mãos, ergue e bate o pé dele no chão à frente;
    as tiras do véu se abrem em leque (asas) e a onda de silhuetas de pó sai (FX)."""
    st = stance()
    lift = stance(hip=V(-0.04, 0, 0.97), pel=(24, -4, 0), chest=(28, -10, 0), head=(10, -10, 0),
                  hand_r=V(0.20, -0.20, 1.40), elb_r=V(-0.2, -0.8, -0.2), stf=V(0.10, 0, 1.0), lg=0.22,
                  elb_l=V(-0.3, 0.6, -0.4), veu=0.25)
    plant = stance(hip=V(0.12, 0, 0.77), pel=(26, 16, 0), chest=(30, 26, 0), head=(12, 2, 0),
                   hand_r=V(0.50, -0.18, 0.72), elb_r=V(-0.4, -0.6, -0.4), stf=V(0.06, 0, 1.0), lg=0.24,
                   foot_r=V(0.40, -0.15, 0.075), knee_r=V(1, -0.2, 0.3), foot_l=V(-0.28, 0.16, 0.075),
                   toe_l=V(0.5, 0.6, -0.5), knee_l=V(1, 0.4, 0.2), veu=1.0)
    keys = [(1, st, "io"), (5, dict(lift, hip=V(-0.03, 0, 0.95), veu=0.1), "io"), (9, lift, "io"),
            (SPECIAL_LANCAR, plant, "i"), (16, dict(plant, hip=V(0.12, 0, 0.76)), "o"), (24, plant, "l"),
            (30, stance(hip=V(0.04, 0, 0.90), hand_r=V(0.30, -0.22, 0.98), veu=0.3), "io"),
            (36, st, "io")]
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
