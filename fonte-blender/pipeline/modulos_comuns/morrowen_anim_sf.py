"""Morrowen — animações novas da luta arcade (Ruína Arcana, rodada pixel/SF).

uso: /home/ruina/bvenv/bin/python morrowen_anim_sf.py -- [--only a,b] [--files m_final,m_anim] [--extract]

Abre os .blend do Morrowen (m_final.blend = fonte dos sprites; m_anim.blend = fonte do glb), faz backup
<nome>_pre_sf.blend (só se ainda não existir), cria/substitui SÓ as actions desta rodada e as corrigidas, e
grava de volta de forma atômica (salva numa cópia temporária e renomeia).

Ações novas: crouch, crouch_down, crouch_block, crouch_punch, crouch_kick, jump, jump_kick, jump_punch,
special, getup, intro.  Corrigidas (giro do tronco limitado para as costas não virarem para a câmera):
kick_front, walk_fwd, jab — reconstruídas a partir do backup *_pre_sf.blend, então rodar de novo não acumula.

Poses à mão: sistema próprio de poses-chave em espaço do personagem (f = frente/+X na tela, l = lado esquerdo
do personagem = lado LONGE da câmera, u = cima), com IK de dois ossos para braços e pernas (cotovelo/joelho
apontados por vetor polar), tronco/cabeça por ângulos (yaw+ = peito para a câmera, pitch+ = curva para a frente,
roll+ = inclina para o lado da câmera), interpolação com easing por segmento. 30 quadros/s na action
(os sprites usam 1 a cada 2 = 15 fps).
"""
import sys, os, math, json
import bpy
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.anim_utils import action_get_channelbag_for_slot

sys.path.insert(0, "/home/ruina/work/scripts")
OUT = "/home/ruina/work/out/morrowen/"
CMU = "/home/ruina/src/una-dinosauria_cmu-mocap/data/"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    if "--" + name in ARGS:
        i = ARGS.index("--" + name)
        return ARGS[i + 1] if i + 1 < len(ARGS) and not ARGS[i + 1].startswith("--") else True
    return default


NEW = ["crouch", "crouch_down", "crouch_block", "crouch_punch", "crouch_kick", "jump", "jump_kick", "jump_punch",
       "special", "getup", "intro"]
FIXED = {  # ação existente -> parâmetros de limit_twist (sprite_common), aplicados sobre a versão original
    "kick_front": dict(lim_p=-30, lim_c=-20, support="thigh_l"),
    "walk_fwd": dict(lim_p=-28, lim_c=-20, support=None),
    "jab": dict(lim_p=-28, lim_c=-20, support=None),
}


# =============================================================== matemática
def W(v):
    """espaço do personagem (f, l, u) -> mundo do Blender (personagem olha para -Y, esquerda = +X)."""
    f, l, u = v
    return Vector((l, -f, u))


def C(v):
    """mundo -> personagem."""
    return (-v.y, v.x, v.z)


def rot(a):
    yaw, pitch, roll = a
    return (Quaternion((0, 0, 1), -math.radians(yaw)) @ Quaternion((1, 0, 0), math.radians(pitch))
            @ Quaternion((0, 1, 0), -math.radians(roll)))


def unrot(q):
    e = q.to_euler("YXZ")
    return (-math.degrees(e.z), math.degrees(e.x), -math.degrees(e.y))


def frac(q, t):
    return Quaternion().slerp(q, t)


def frame_from(u, n):
    u = u.normalized(); n = (n - n.dot(u) * u).normalized(); b = u.cross(n)
    return Matrix((u, n, b)).transposed()       # colunas u, n, b


def map_frames(u0, n0, u1, n1):
    return (frame_from(u1, n1) @ frame_from(u0, n0).transposed()).to_quaternion()


Q = lambda ax, a: Quaternion(ax, math.radians(a))
FIST = {}
for s in "lr":
    for fg in ("index", "middle", "ring", "pinky"):
        for k, a in ((1, 75), (2, 95), (3, 60)):
            FIST[f"{fg}_0{k}_{s}"] = Q((1, 0, 0), a)
    FIST[f"thumb_01_{s}"] = Q((1, 0, 0), 30)
    FIST[f"thumb_02_{s}"] = Q((1, 0, 0), 30)
    FIST[f"thumb_03_{s}"] = Q((1, 0, 0), 40)
# mão aberta tipo "garra" (dedos levemente curvados, para bater no chão)
CLAW = {}
for s in "lr":
    for fg in ("index", "middle", "ring", "pinky"):
        for k, a in ((1, 18), (2, 22), (3, 14)):
            CLAW[f"{fg}_0{k}_{s}"] = Q((1, 0, 0), a)
    for k in (1, 2, 3):
        CLAW[f"thumb_0{k}_{s}"] = Q((1, 0, 0), 8)


# =============================================================== rig / pose
class Rig:
    def __init__(self, arm):
        self.arm = arm
        B = arm.data.bones
        self.R0 = {b.name: b.matrix_local.to_quaternion() for b in B}
        self.H0 = {b.name: b.head_local.copy() for b in B}
        self.par = {b.name: (b.parent.name if b.parent else None) for b in B}
        self.order = []
        seen = set()
        def visit(b):
            if b.name in seen: return
            if b.parent: visit(b.parent)
            seen.add(b.name); self.order.append(b.name)
        for b in B: visit(b)
        H = self.H0
        self.len = {}
        for s in "lr":
            self.len["arm_" + s] = ((H["lowerarm_" + s] - H["upperarm_" + s]).length, (H["hand_" + s] - H["lowerarm_" + s]).length)
            self.len["leg_" + s] = ((H["calf_" + s] - H["thigh_" + s]).length, (H["foot_" + s] - H["calf_" + s]).length)
        # eixos de dobra de repouso: braço pelo próprio repouso (bem dobrado); perna = lateral (+X)
        self.n0 = {}
        for s in "lr":
            u0 = (H["lowerarm_" + s] - H["upperarm_" + s]).normalized(); l0 = (H["hand_" + s] - H["lowerarm_" + s]).normalized()
            self.n0["arm_" + s] = u0.cross(l0).normalized()
            t0 = (H["calf_" + s] - H["thigh_" + s]).normalized()
            x = Vector((1, 0, 0)); self.n0["leg_" + s] = (x - x.dot(t0) * t0).normalized()

    def ik(self, kind, s, S, T, pole):
        """dois ossos: S = ombro/quadril, T = punho/tornozelo, pole = direção do cotovelo/joelho (mundo).
        devolve (D_sup, D_inf, T_real, E)."""
        L1, L2 = self.len[kind + "_" + s]
        d = T - S; dist = d.length
        dh = d.normalized()
    # trava anatômica (17/12): a junta (cotovelo/joelho) dobra no máximo 150 graus, como num corpo real
        dist = min(max(dist, math.sqrt(L1 * L1 + L2 * L2 - 2 * L1 * L2 * math.cos(math.radians(30))) + 1e-3), L1 + L2 - 1e-4)
        p = pole - pole.dot(dh) * dh
        if p.length < 1e-6:
            p = Vector((0, 0, 1)) - dh.z * dh
        p.normalize()
        ca = (L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist)
        a = math.acos(max(-1, min(1, ca)))
        E = S + L1 * (math.cos(a) * dh + math.sin(a) * p)
        T2 = S + dh * dist
        u = (E - S).normalized(); lo = (T2 - E).normalized()
        n = p.cross(dh).normalized()
        H = self.H0
        b1, b2, b3 = (("upperarm_", "lowerarm_", "hand_") if kind == "arm" else ("thigh_", "calf_", "foot_"))
        u0 = (H[b2 + s] - H[b1 + s]).normalized(); l0 = (H[b3 + s] - H[b2 + s]).normalized()
        n0 = self.n0[kind + "_" + s]
        if kind == "leg":
            # n0 da perna é o lateral ortogonalizado na coxa; para a canela, o mesmo eixo ortogonalizado nela
            n0u = n0; n0l = (n0 - n0.dot(l0) * l0).normalized()
            D1 = map_frames(u0, n0u, u, n); D2 = map_frames(l0, n0l, lo, n)
        else:
            D1 = map_frames(u0, n0, u, n); D2 = map_frames(l0, n0, lo, n)
        return D1, D2, T2, E

    def solve(self, P):
        """P: dict de parâmetros (espaço do personagem). devolve {osso: basis quat}, loc da pelve, H (cabeças)."""
        H0, R0, par = self.H0, self.R0, self.par
        D = {}; H = {}
        Rp = rot(P["pr"]); Rc = rot(P["ch"]); Rh = rot(P.get("hd", (0, 0, 0)))
        for b in self.order:
            p = par[b]
            if p is None:
                D[b] = Quaternion(); H[b] = H0[b].copy(); continue
            H[b] = H[p] + D[p] @ (H0[b] - H0[p])
            D[b] = D[p]
            if b == "pelvis":
                D[b] = Rp; H[b] = W(P["pel"])
            elif b == "spine_01": D[b] = Rp @ frac(Rc, 0.30)
            elif b == "spine_02": D[b] = Rp @ frac(Rc, 0.62)
            elif b == "spine_03": D[b] = Rp @ Rc
            elif b == "neck_01": D[b] = D[p] @ frac(Rh, 0.45)
            elif b == "head": D[b] = D["spine_03"] @ Rh
            elif b.startswith("clavicle_"):
                s = b[-1]; D[b] = D[p] @ rot(P.get("cv" + s, (0, 0, 0)))
            elif b.startswith("upperarm_"):
                s = b[-1]
                D1, D2, T2, E = self.ik("arm", s, H[b], W(P["h" + s]), W(P["e" + s]))
                D[b] = D1; self._lower = D2
            elif b.startswith("lowerarm_"):
                s = b[-1]
                tw = max(-60.0, min(60.0, P.get("tw" + s, 0.0)))   # trava anatômica (17/12): giro do antebraço até 60 graus
                D[b] = Quaternion(self._lower_axis(b), math.radians(tw)) @ self._lower if tw else self._lower
            elif b.startswith("hand_"):
                s = b[-1]; D[b] = D[p] @ rot(P.get("w" + s, (0, 0, 0)))
            elif b.startswith("thigh_"):
                s = b[-1]
                D1, D2, T2, E = self.ik("leg", s, H[b], W(P["f" + s]), W(P["k" + s]))
                D[b] = D1; self._lowerleg = D2
            elif b.startswith("calf_"):
                D[b] = self._lowerleg
            elif b.startswith("foot_"):
                s = b[-1]; D[b] = rot(P.get("ft" + s, (0, 0, 0)))
            elif b.startswith("ball_"):
                s = b[-1]; D[b] = D[p] @ Quaternion((1, 0, 0), -math.radians(P.get("to" + s, 0.0)))
        basis = {}
        for b in self.order:
            p = par[b]
            if p is None: basis[b] = Quaternion(); continue
            basis[b] = R0[b].inverted() @ D[p].inverted() @ D[b] @ R0[b]
        fist = P.get("fist", 1.0); claw = P.get("claw", 0.0)
        for s in "lr":
            fs = P.get("fist" + s, fist); cl = P.get("claw" + s, claw)
            for k in FIST:
                if k.endswith("_" + s):
                    q = Quaternion().slerp(FIST[k], fs)
                    if cl > 0: q = q.slerp(CLAW[k], cl)
                    basis[k] = q
        loc = R0["pelvis"].inverted() @ (H["pelvis"] - H0["pelvis"])
        self.D = D
        return basis, loc, H

    def _lower_axis(self, b):
        s = b[-1]
        return (self._lower @ (self.H0["hand_" + s] - self.H0[b])).normalized()


# =============================================================== keyframes -> action
def ease(t, mode):
    if mode == "lin": return t
    if mode == "in": return t * t
    if mode == "in3": return t * t * t
    if mode == "out": return 1 - (1 - t) ** 2
    if mode == "out3": return 1 - (1 - t) ** 3
    if mode == "hold": return 0.0
    return t * t * (3 - 2 * t)          # "io"


def lerp_param(a, b, t):
    if isinstance(a, (int, float)): return a + (b - a) * t
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def expand(keys):
    """keys: lista (frame, dict, ease_para_chegar). Parâmetros ausentes herdam da chave anterior."""
    full = []; cur = {}
    for fr, d, *e in keys:
        cur = dict(cur); cur.update(d); full.append((fr, cur, e[0] if e else "io"))
    return full


def sample(full, f):
    if f <= full[0][0]: return full[0][1]
    for (f0, a, _), (f1, b, e) in zip(full, full[1:]):
        if f0 <= f <= f1:
            t = ease((f - f0) / max(1e-9, f1 - f0), e)
            return {k: lerp_param(a[k], b.get(k, a[k]), t) for k in a}
    return full[-1][1]


def make_action(rig, name, keys, extra=None, trim=0):
    """cria a action 'name' (substitui se existir) com um quadro por frame de 1 até a última chave."""
    arm = rig.arm
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    arm.animation_data_create(); arm.animation_data.action = act
    for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
    full = expand(keys)
    n = int(full[-1][0]) - trim
    prev = {}
    for f in range(1, n + 1):
        P = sample(full, f)
        if extra: P = extra(f, dict(P))
        basis, loc, H = rig.solve(P)
        for b in rig.order:
            q = basis[b]
            if b in prev and q.dot(prev[b]) < 0: q = -q
            prev[b] = q
            pb = arm.pose.bones[b]; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group=b)
        pb = arm.pose.bones["pelvis"]; pb.location = loc
        pb.keyframe_insert("location", frame=f, group="pelvis")
    act.use_fake_user = True
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    return act


def fk_check(rig, act, f, P):
    arm = rig.arm
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(f)
    _, _, H = rig.solve(P)
    err = max((arm.pose.bones[b].head - H[b]).length for b in ("hand_l", "hand_r", "foot_l", "foot_r", "head"))
    return err


# =============================================================== pose de referência (idle quadro 1)
def extract(rig, act_name="idle", f=1):
    arm = rig.arm
    act = bpy.data.actions[act_name]
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(f)
    PB = arm.pose.bones
    Dq = {b.name: b.matrix.to_quaternion() @ rig.R0[b.name].inverted() for b in PB}
    P = {"pel": C(PB["pelvis"].head), "pr": unrot(Dq["pelvis"]),
         "ch": unrot(Dq["pelvis"].inverted() @ Dq["spine_03"]),
         "hd": unrot(Dq["spine_03"].inverted() @ Dq["head"])}
    for s in "lr":
        P["h" + s] = C(PB["hand_" + s].head)
        el = PB["lowerarm_" + s].head; sh = PB["upperarm_" + s].head; wr = PB["hand_" + s].head
        dh = (wr - sh).normalized(); pv = (el - sh); pv = pv - pv.dot(dh) * dh
        P["e" + s] = C(pv.normalized())
        P["f" + s] = C(PB["foot_" + s].head)
        kn = PB["calf_" + s].head; hp = PB["thigh_" + s].head; an = PB["foot_" + s].head
        dh = (an - hp).normalized(); pv = kn - hp; pv = pv - pv.dot(dh) * dh
        P["k" + s] = C(pv.normalized())
        P["ft" + s] = unrot(Dq["foot_" + s])
    return {k: (tuple(round(x, 4) for x in v) if isinstance(v, tuple) else v) for k, v in P.items()}


# =============================================================== utilidades de pose
def shift_u(P, du):
    Q2 = dict(P)
    for k in ("pel", "hl", "hr", "fl", "fr"):
        f, l, u = Q2[k]; Q2[k] = (f, l, u + du)
    return Q2


def mix(A, B, t):
    return {k: lerp_param(A[k], B.get(k, A[k]), t) for k in A}


def add(P, **kw):
    """soma deslocamentos: add(P, pel=(0,0,-.02), ch=(0,2,0))"""
    Q2 = dict(P)
    for k, v in kw.items():
        Q2[k] = lerp_param(Q2[k], tuple(a + b for a, b in zip(Q2[k], v)), 1.0) if isinstance(v, tuple) else Q2[k] + v
    return Q2


def ST_from(rig):
    """pose base em pé = idle quadro 1 com os tornozelos na altura real (0.088 m)."""
    P = extract(rig)
    du = 0.088 - min(P["fl"][2], P["fr"][2])
    P = shift_u(P, du)
    P.update({"fist": 1.0, "claw": 0.0, "tol": 0.0, "tor": 0.0, "cvl": (0, 0, 0), "cvr": (0, 0, 0),
              "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0})
    return P


# pose agachada de guarda (todas as chaves; as ações partem dela)
CR = {
    "pel": (-0.02, 0.0, 0.50), "pr": (-12, 20, 3), "ch": (16, 24, 0), "hd": (-4, -38, 0),
    "fr": (0.37, -0.29, 0.088), "ftr": (-8, 0, 0), "kr": (1.0, -0.3, 0.3), "tor": 0.0,
    "fl": (-0.36, 0.30, 0.115), "ftl": (-14, 30, 0), "kl": (0.8, 0.4, -0.4), "tol": 30.0,
    "hl": (0.48, 0.10, 0.97), "el": (-0.25, 0.55, -1.0),
    "hr": (0.37, -0.15, 0.87), "er": (-0.25, -0.55, -1.0),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
    "fist": 1.0, "claw": 0.0,
}


def moves(ST):
    M = {}
    # ---------------------------------------------------------- crouch (loop, respiração pesada)
    br = add(CR, pel=(0, 0, -0.018), ch=(0, 3, 0), hd=(0, -2, 0), hl=(0, 0, -0.015), hr=(0, 0, -0.015),
             cvl=(0, 0, -2), cvr=(0, 0, 2))
    M["crouch"] = [(1, CR), (16, br, "io"), (31, CR, "io")]      # 31 = 1 -> 15 quadros a 15 fps (o 16o seria o 1o)
    # ---------------------------------------------------------- crouch_down (3 quadros)
    low = add(CR, pel=(0, 0, -0.035), ch=(0, 4, 0))
    M["crouch_down"] = [(1, mix(ST, CR, 0.38)), (3, mix(ST, CR, 0.82), "out"), (5, low, "out")]
    # ---------------------------------------------------------- crouch_block (3 quadros, segura o último)
    bl = dict(CR)
    bl.update({"pel": (-0.06, 0.0, 0.47), "pr": (-10, 16, 3), "ch": (10, 32, 0), "hd": (-2, -40, 0),
               "hl": (0.34, 0.06, 1.05), "el": (0.2, 0.4, -1.0),
               "hr": (0.31, -0.13, 0.95), "er": (0.2, -0.4, -1.0)})
    M["crouch_block"] = [(1, mix(CR, bl, 0.55), "out"), (3, add(bl, pel=(-0.012, 0, -0.01)), "out"), (5, bl, "io")]
    # ---------------------------------------------------------- crouch_punch (esq. = mão longe; peito abre p/ câmera)
    ant = add(CR, ch=(-8, 0, 0), hl=(-0.08, 0, -0.02), pel=(-0.02, 0, 0))
    hit = dict(CR)
    hit.update({"pel": (0.06, 0.0, 0.48), "pr": (0, 22, 2), "ch": (30, 22, -4), "hd": (-20, -36, 0),
                "hl": (1.25, 0.02, 0.86), "el": (0.0, 0.6, -1.0), "twl": -30.0,
                "hr": (0.20, -0.17, 0.90), "er": (-0.4, -0.5, -1.0)})
    M["crouch_punch"] = [(1, CR), (3, ant, "out"), (5, mix(ant, hit, 0.5), "lin"), (7, hit, "out3"), (9, add(hit, hl=(0.02, 0, 0)), "lin"), (11, mix(hit, CR, 0.4), "io"), (13, mix(hit, CR, 0.8), "io"), (15, CR, "io")]
    # ---------------------------------------------------------- crouch_kick: rasteira com a perna da frente (perto)
    sw0 = dict(CR)   # afunda, mão longe apoiada no chão à frente, perna da frente recolhida
    sw0.update({"pel": (-0.02, 0.0, 0.42), "pr": (-2, 30, 6), "ch": (16, 34, 2), "hd": (-8, -52, 0),
                "fl": (-0.32, 0.32, 0.11), "ftl": (-10, 38, 0), "tol": 38.0, "kl": (0.9, 0.4, -0.2),
                "fr": (0.16, -0.36, 0.12), "ftr": (-25, 15, 0), "kr": (0.7, -0.7, 0.3),
                "hl": (0.52, 0.26, 0.06), "el": (-0.6, 0.7, 0.2),
                "hr": (0.46, -0.24, 0.86), "er": (-0.3, -0.6, -1.0)})
    sw1 = dict(sw0)
    sw1.update({"pel": (0.03, 0.0, 0.41), "fr": (0.62, -0.58, 0.11), "ftr": (-40, 25, -20), "kr": (0.3, -1.0, 0.5)})
    sw2 = dict(sw0)  # impacto: perna toda estendida rente ao chão, bem à frente
    sw2.update({"pel": (0.08, 0.0, 0.34), "pr": (6, 32, 8), "ch": (10, 36, 4), "hd": (-6, -54, 0),
                "fr": (1.25, -0.30, 0.105), "ftr": (-20, 40, -25), "kr": (0.0, -0.3, 1.0),
                "fl": (-0.32, 0.32, 0.11), "kl": (0.9, 0.5, -0.1),
                "hl": (0.58, 0.26, 0.06), "hr": (0.55, -0.26, 0.72)})
    sw3 = add(sw2, fr=(0.0, 0.14, 0.0), ftr=(10, 0, 0))
    M["crouch_kick"] = [(1, CR), (3, sw0, "out"), (5, sw1, "in"), (7, sw2, "out"), (9, sw3, "lin"),
                        (11, add(sw3, fr=(-0.05, 0.05, 0)), "lin"), (14, mix(sw3, sw0, 0.6), "io"),
                        (17, mix(sw0, CR, 0.6), "io"), (19, CR, "io")]
    # ---------------------------------------------------------- jump (raiz parada; o jogo faz a parábola)
    up = dict(ST)
    up.update({"pel": (0.0, 0.0, 0.96), "pr": (-10, 4, 2), "ch": (12, 6, 0), "hd": (0, -4, 0),
               "fr": (0.06, -0.20, 0.10), "ftr": (-6, 45, 0), "kr": (1, 0, 0), "tor": 0.0,
               "fl": (-0.10, 0.20, 0.14), "ftl": (-10, 50, 0), "kl": (1, 0.1, 0), "tol": 0.0,
               "hl": (0.36, 0.22, 1.78), "el": (-0.2, 0.6, -0.5), "hr": (0.28, -0.26, 1.68), "er": (-0.2, -0.6, -0.5)})
    tuck = dict(up)
    tuck.update({"pel": (0.0, 0.0, 0.96), "pr": (-8, 24, 2), "ch": (14, 24, 0), "hd": (0, -30, 0),
                 "fr": (0.14, -0.22, 0.48), "ftr": (-6, 30, 0), "kr": (1, 0, 0.6),
                 "fl": (-0.04, 0.22, 0.52), "ftl": (-10, 35, 0), "kl": (1, 0.1, 0.6),
                 "hl": (0.50, 0.14, 1.30), "el": (-0.1, 0.6, -1.0), "hr": (0.40, -0.18, 1.18), "er": (-0.1, -0.6, -1.0)})
    land = dict(tuck)
    land.update({"pr": (-12, 10, 2), "ch": (12, 12, 0), "hd": (0, -12, 0),
                 "fr": (0.16, -0.26, 0.16), "ftr": (-8, 22, 0), "kr": (1, -0.1, 0.1),
                 "fl": (-0.16, 0.26, 0.20), "ftl": (-12, 28, 0), "kl": (1, 0.2, 0),
                 "hl": (0.48, 0.34, 1.38), "el": (-0.3, 0.7, -0.6), "hr": (0.30, -0.40, 1.26), "er": (-0.3, -0.7, -0.6)})
    M["jump"] = [(1, up), (5, mix(up, tuck, 0.55), "out"), (9, tuck, "out"), (17, add(tuck, fr=(0, 0, 0.02), fl=(0, 0, 0.02)), "io"),
                 (23, mix(tuck, land, 0.6), "io"), (27, land, "out"), (29, land, "lin")]
    # ---------------------------------------------------------- jump_kick (perna perto estendida p/ frente-baixo)
    ch_ = dict(tuck)
    ch_.update({"fr": (0.34, -0.22, 0.62), "kr": (1, -0.1, 0.8), "pr": (-2, 10, 2), "ch": (12, 12, 0)})
    kk = dict(tuck)
    kk.update({"pel": (0.0, 0.0, 0.96), "pr": (4, -6, 4), "ch": (10, 6, 2), "hd": (-6, 2, 0),
               "fr": (0.98, -0.24, 0.47), "ftr": (-10, 40, -10), "kr": (0, 0, 1),
               "fl": (-0.10, 0.24, 0.50), "ftl": (-10, 35, 0), "kl": (1, 0.1, 0.4),
               "hl": (0.40, 0.30, 1.40), "el": (-0.2, 0.7, -0.8), "hr": (-0.12, -0.36, 1.20), "er": (-0.6, -0.5, -0.3)})
    M["jump_kick"] = [(1, tuck), (3, ch_, "out"), (5, mix(ch_, kk, 0.7), "out3"), (7, kk, "out"),
                      (11, add(kk, fr=(0.01, 0, -0.01)), "lin"), (15, add(kk, fr=(0.0, 0, -0.01)), "lin")]
    # ---------------------------------------------------------- jump_punch (mão longe para baixo/frente)
    jp = dict(tuck)
    jp.update({"pr": (2, 22, 2), "ch": (30, 20, -4), "hd": (-14, -18, 0),
               "hl": (1.15, 0.04, 0.70), "el": (0, 0.6, -0.6), "twl": -30.0,
               "hr": (0.15, -0.22, 1.25), "er": (-0.4, -0.5, -0.8)})
    jant = add(tuck, ch=(-8, 4, 0), hl=(-0.12, 0, 0.12))
    M["jump_punch"] = [(1, tuck), (3, jant, "out"), (5, mix(jant, jp, 0.5), "lin"), (7, jp, "out3"), (9, add(jp, hl=(0.01, 0, -0.01)), "lin"), (13, add(jp, hl=(0.0, 0, -0.01)), "lin")]
    # ---------------------------------------------------------- special: Raízes do Bosque
    sp_dip = dict(ST)
    sp_dip.update({"pel": add(ST, pel=(-0.03, 0, -0.07))["pel"], "ch": (10, 26, 0), "hd": (0, -20, 0),
                   "hl": (0.10, 0.30, 0.95), "el": (-0.6, 0.6, -0.3), "hr": (0.00, -0.32, 0.92), "er": (-0.6, -0.6, -0.3)})
    sp_up = dict(ST)
    sp_up.update({"pel": add(ST, pel=(-0.04, 0, 0.04))["pel"], "pr": (-8, -6, 0), "ch": (22, -16, 0), "hd": (-6, -18, 0),
                  "hl": (0.08, 0.20, 2.30), "el": (-0.4, 0.8, 0.0), "hr": (0.02, -0.22, 2.26), "er": (-0.4, -0.8, 0.0),
                  "ftl": (-15, 30, -8), "tol": 25.0, "ftr": (-14, 26, 8), "tor": 25.0,
                  "fist": 0.0, "claw": 1.0, "wl": (0, -30, 0), "wr": (0, -30, 0)})
    sp_mid = dict(sp_up)
    sp_mid.update({"pel": (0.06, 0.0, 0.70), "pr": (-8, 30, 0), "ch": (18, 30, 0), "hd": (-4, -40, 0),
                   "hl": (0.95, 0.20, 1.05), "el": (-0.6, 0.6, 0.4), "hr": (0.90, -0.20, 0.98), "er": (-0.6, -0.6, 0.4),
                   "fr": (0.30, -0.28, 0.088), "kr": (1, -0.2, 0.1), "ftr": (-8, 0, 0), "tor": 0.0,
                   "fl": (-0.32, 0.28, 0.11), "kl": (0.9, 0.3, -0.3), "ftl": (-14, 24, 0), "tol": 24.0})
    sp_hit = dict(sp_mid)
    sp_hit.update({"pel": (0.10, 0.0, 0.50), "pr": (-6, 44, 0), "ch": (14, 36, 0), "hd": (-4, -56, 0),
                   "hl": (0.88, 0.18, 0.07), "el": (-0.8, 0.6, 0.5), "hr": (0.84, -0.20, 0.07), "er": (-0.8, -0.6, 0.5),
                   "wl": (0, -60, 0), "wr": (0, -60, 0),
                   "fr": (0.34, -0.30, 0.088), "kr": (1, -0.3, 0.2), "fl": (-0.36, 0.30, 0.11), "kl": (0.9, 0.4, -0.5)})
    sp_sq = add(sp_hit, pel=(0, 0, -0.03), ch=(0, 4, 0), hl=(0.01, 0, 0), hr=(0.01, 0, 0))
    M["special"] = [(1, ST), (5, sp_dip, "io"), (11, sp_up, "out"), (14, add(sp_up, hl=(0, 0, 0.03), hr=(0, 0, 0.03)), "io"),
                    (17, sp_mid, "in"), (19, sp_hit, "in"), (21, sp_sq, "out"), (27, add(sp_sq, pel=(0, 0, 0.01)), "io"),
                    (31, mix(sp_hit, ST, 0.45), "io"), (35, mix(ST, sp_dip, 0.15), "io"), (37, ST, "io")]
    # ---------------------------------------------------------- intro: ergue-se do chão como árvore e abre os galhos
    i0 = dict(CR)
    i0.update({"pel": (-0.04, 0.0, 0.46), "pr": (-12, 30, 3), "ch": (10, 40, 0), "hd": (0, 20, 0),
               "hl": (0.30, 0.30, 0.25), "el": (-0.5, 0.6, 0.2), "hr": (0.24, -0.32, 0.22), "er": (-0.5, -0.6, 0.2),
               "fist": 0.0, "claw": 1.0})
    i1 = dict(ST)
    i1.update({"pel": add(ST, pel=(-0.02, 0, -0.10))["pel"], "pr": (-12, 14, 3), "ch": (14, 16, 0), "hd": (0, 0, 0),
               "hl": (0.25, 0.45, 1.00), "el": (-0.6, 0.6, -0.2), "hr": (0.18, -0.48, 0.95), "er": (-0.6, -0.6, -0.2),
               "fist": 0.0, "claw": 1.0})
    roar = dict(ST)
    roar.update({"pel": add(ST, pel=(-0.03, 0, 0.02))["pel"], "pr": (-8, -4, 0), "ch": (26, -14, 0), "hd": (-4, -26, 0),
                 "hl": (0.10, 0.72, 1.92), "el": (-0.3, 0.5, -0.8), "hr": (0.02, -0.72, 1.85), "er": (-0.3, -0.5, -0.8),
                 "fist": 0.0, "claw": 1.0, "wl": (0, -20, 0), "wr": (0, -20, 0)})
    M["intro"] = [(1, i0), (3, add(i0, pel=(0, 0, 0.01)), "io"), (11, i1, "io"), (17, roar, "out"),
                  (23, add(roar, hl=(0, 0.03, 0.03), hr=(0, -0.03, 0.03), ch=(2, -2, 0)), "io"),
                  (27, mix(roar, ST, 0.6), "io"), (31, ST, "io")]
    return M


LOOP_ACTS = {"crouch"}         # última chave = primeira; corta 1 frame para o loop não repetir quadro
SPECIAL_LAUNCH_SRC = 19      # frame da action em que as mãos batem no chão


# =============================================================== getup (mocap CMU 139_16, levantar de bruços)
def act_pose(act, f):
    cb = action_get_channelbag_for_slot(act, act.slots[0])
    rq, loc = {}, None
    tmp = {}
    for c in cb.fcurves:
        tmp.setdefault(c.data_path, {})[c.array_index] = c.evaluate(f)
    for path, comps in tmp.items():
        if path.endswith("rotation_quaternion"):
            rq[path.split('"')[1]] = Quaternion([comps[i] for i in range(4)])
        elif path == 'pose.bones["pelvis"].location':
            loc = Vector([comps[i] for i in range(3)])
    return rq, loc


def key_pose(arm, f, rq, loc, prev):
    for pb in arm.pose.bones:
        q = rq.get(pb.name, Quaternion())
        if pb.name in prev and q.dot(prev[pb.name]) < 0: q = -q
        prev[pb.name] = q
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=f, group=pb.name)
    pb = arm.pose.bones["pelvis"]; pb.location = loc
    pb.keyframe_insert("location", frame=f, group="pelvis")


GETUP_SRC = ("139/139_16", 150, 430, 2.2)    # arquivo, frame inicial/final (120 fps), aceleração


def build_getup(rig, log=print):
    import retarget as R
    arm = rig.arm; sc = bpy.context.scene
    f_, a, b, speed = GETUP_SRC
    src = R.import_bvh(CMU + f_ + ".bvh")
    raw = R.retarget(src, arm, a, b, name="_getup_raw", yaw="auto", finger_curl=FIST,
                     fps_src=120 * speed, in_place=False, keep_root_xy=False)
    bvh_act = src.animation_data.action if src.animation_data else None
    bpy.data.objects.remove(src, do_unlink=True)
    if bvh_act: bpy.data.actions.remove(bvh_act)
    n = int(raw.frame_range[1])
    kd = bpy.data.actions["knockdown"]; idle = bpy.data.actions["idle"]
    kq, kl = act_pose(kd, kd.frame_range[1])
    iq, il = act_pose(idle, 1)
    r0q, r0l = act_pose(raw, 1)
    rnq, rnl = act_pose(raw, n)
    Rp = rig.R0["pelvis"]; Ri = Rp.inverted()
    kw, iw, r0w, rnw = (Rp @ v for v in (kl, il, r0l, rnl))   # deslocamentos da pelve em espaço do armature
    # começa onde o knockdown terminou; mantém o deslocamento natural do levantar (ele recua para cima dos pés)
    # e termina na altura do idle. O jogo precisa mover o nó pelo "desloc_final" do meta ao acabar.
    off0 = kw - r0w
    dz = iw.z - (rnw.z + off0.z)
    log("GETUP raw n=%d travel %s  off0 %s dz %.3f" % (n, tuple(round(x, 3) for x in C(rnw - r0w)), tuple(round(x, 3) for x in C(off0)), dz))
    K0, K1 = 6, 8
    old = bpy.data.actions.get("getup")
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new("getup")
    arm.animation_data.action = act
    end_w = rnw + off0 + Vector((0, 0, dz))
    prev = {}
    for f in range(1, n + 1):
        rq, rl = act_pose(raw, f)
        t = (f - 1) / (n - 1)
        s = t * t * (3 - 2 * t)
        locw = Rp @ rl + off0 + Vector((0, 0, dz * s))
        q = {k: rq.get(k, Quaternion()) for k in set(rq) | set(kq) | set(iq)}
        w0 = max(0.0, 1 - (f - 1) / K0); w0 = w0 * w0 * (3 - 2 * w0)
        w1 = max(0.0, 1 - (n - f) / K1); w1 = w1 * w1 * (3 - 2 * w1)
        for k in q:
            qq = q[k]
            if w0 > 0: qq = qq.slerp(kq.get(k, Quaternion()), w0)
            if w1 > 0: qq = qq.slerp(iq.get(k, Quaternion()), w1)
            q[k] = qq
        if w0 > 0: locw = locw.lerp(kw, w0)
        if w1 > 0: locw = locw.lerp(Vector((end_w.x, end_w.y, iw.z)), w1)
        loc = Ri @ locw
        key_pose(arm, f, q, loc, prev)
    act.use_fake_user = True
    arm.animation_data.action_slot = act.slots[0]
    bpy.data.actions.remove(raw)
    return act


# =============================================================== correções das existentes
def fix_twists(arm, backup_path, names, log=print):
    import sprite_common as S
    with bpy.data.libraries.load(backup_path, link=False) as (src, dst):
        dst.actions = [n for n in names if n in src.actions]
    for a in list(dst.actions):
        nm = a.name.split(".")[0]
        cur = bpy.data.actions.get(nm)
        if cur and cur is not a:
            bpy.data.actions.remove(cur)
        a.name = nm; a.use_fake_user = True
        S.limit_twist(arm, nm, log=log, **FIXED[nm])


# =============================================================== main
def atomic_save(path):
    tmp = path + ".tmp_sf.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, path)
    for extra in (tmp + "1",):
        if os.path.exists(extra): os.remove(extra)


def process(fname, only):
    import shutil
    path = OUT + fname + ".blend"
    bk = OUT + fname + "_pre_sf.blend"
    if not os.path.exists(bk):
        shutil.copy2(path, bk); print("BACKUP", bk)
    bpy.ops.wm.open_mainfile(filepath=path)
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    rig = Rig(arm)
    ST = ST_from(rig)
    M = moves(ST)
    todo = [n for n in NEW + list(FIXED) if not only or n in only]
    for a in list(bpy.data.actions):          # restos de importação BVH de rodadas anteriores
        if a.name[:1].isdigit() and "_" in a.name: bpy.data.actions.remove(a)
    for name in todo:
        if name in M:
            act = make_action(rig, name, M[name], trim=1 if name in LOOP_ACTS else 0)
            if name == "special":
                act["evento"] = {"lancar": (SPECIAL_LAUNCH_SRC - 1) // 2}
            print("ACT", name, act.frame_range[:])
        elif name == "getup":
            act = build_getup(rig); print("ACT getup", act.frame_range[:])
        elif name in FIXED:
            fix_twists(arm, bk, [name]); print("FIX", name)
    arm.animation_data.action = None
    atomic_save(path)
    print("SALVO", path, sorted(a.name for a in bpy.data.actions))


def main():
    only = [x for x in str(arg("only", "")).split(",") if x and x != "True"]
    files = str(arg("files", "m_final,m_anim")).split(",")
    for fn in files:
        process(fn, only)


if __name__ == "__main__" and not globals().get("NO_MAIN"):
    main()
