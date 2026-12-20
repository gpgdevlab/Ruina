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



# --- ajudantes (v3_lib.py)
CAM_YAW, CAM_PITCH = 20.0, 6.0
def view_dirs():
    y, p = math.radians(CAM_YAW), math.radians(CAM_PITCH)
    d = Vector((math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p)))
    right = Vector((d.y, -d.x, 0)).normalized()
    up = right.cross(d).normalized()
    return d, right, up
class Helper:
    def __init__(self, rig):
        self.rig = rig

    def heads(self, P):
        _, _, H = self.rig.solve(P)
        return {k: C(v) for k, v in H.items()}

    def punch(self, P, s, df, du, ext=1.10, lat=None):
        """mão 's' esticada a partir do ombro na direção (df, du) (plano da tela); ext>1 = totalmente reta."""
        H = self.heads(P)
        S = H["upperarm_" + s]
        L1, L2 = self.rig.len["arm_" + s]
        n = math.hypot(df, du); df, du = df / n, du / n
        l = S[1] if lat is None else lat
        Q = dict(P); Q["h" + s] = (S[0] + df * (L1 + L2) * ext, l, S[2] + du * (L1 + L2) * ext)
        return Q

    def kick(self, P, s, df, du, ext=1.10, lat=None):
        H = self.heads(P)
        S = H["thigh_" + s]
        L1, L2 = self.rig.len["leg_" + s]
        n = math.hypot(df, du); df, du = df / n, du / n
        l = S[1] if lat is None else lat
        Q = dict(P); Q["f" + s] = (S[0] + df * (L1 + L2) * ext, l, S[2] + du * (L1 + L2) * ext)
        return Q

    def shoulder(self, P, s): return self.heads(P)["upperarm_" + s]
    def hip(self, P, s): return self.heads(P)["thigh_" + s]


# ------------------------------------------------------------------ prévia em palitos (câmera do jogo)
def stick_sheet(rig, actions, path, scale=3, only=None):
    from PIL import Image, ImageDraw
    d, right, up = view_dirs()
    PPM = 63 * scale
    rows = []
    for name, keys in actions.items():
        if only and name not in only: continue
        full = expand([(2 * g + 1, P, *e) for g, P, *e in keys])
        nmax = int(full[-1][0])
        frames = list(range(1, nmax + 1, 2))
        rows.append((name, [(f, sample(full, f)) for f in frames]))
    CW, CH = int(1.7 * PPM), int(2.0 * PPM)
    ncol = max(len(r[1]) for r in rows)
    img = Image.new("RGB", (ncol * CW, len(rows) * CH), (28, 28, 40))
    dr = ImageDraw.Draw(img)
    for ri, (name, fr) in enumerate(rows):
        for ci, (f, P) in enumerate(fr):
            _, _, H = rig.solve(P)
            ox, oy = ci * CW + int(0.55 * PPM), ri * CH + int(1.85 * PPM)
            def pj(v):
                return (ox + v.dot(right) * PPM, oy - (v.dot(up) - Vector((0, 0, 0)).dot(up)) * PPM)
            dr.line([(ci * CW, oy), (ci * CW + CW - 4, oy)], fill=(70, 70, 90))
            def seg(a, b, col, w):
                dr.line([pj(H[a]), pj(H[b])], fill=col, width=w)
            far, near, mid = (90, 110, 160), (250, 200, 120), (220, 220, 220)
            for s, col in (("l", far), ("r", near)) if True else ():
                pass
            for s, col in (("l", far),):
                seg("thigh_" + s, "calf_" + s, col, 3 * scale // 2); seg("calf_" + s, "foot_" + s, col, 3 * scale // 2)
                seg("foot_" + s, "ball_" + s, col, scale)
                seg("upperarm_" + s, "lowerarm_" + s, col, scale); seg("lowerarm_" + s, "hand_" + s, col, scale)
            seg("pelvis", "spine_03", mid, 2 * scale); seg("spine_03", "neck_01", mid, 2 * scale); seg("neck_01", "head", mid, scale)
            seg("thigh_l", "thigh_r", mid, scale); seg("upperarm_l", "upperarm_r", mid, scale)
            hx, hy = pj(H["head"]); dr.ellipse([hx - 4 * scale, hy - 9 * scale, hx + 4 * scale, hy - scale], outline=mid, width=scale)
            for s, col in (("r", near),):
                seg("thigh_" + s, "calf_" + s, col, 3 * scale // 2); seg("calf_" + s, "foot_" + s, col, 3 * scale // 2)
                seg("foot_" + s, "ball_" + s, col, scale)
                seg("upperarm_" + s, "lowerarm_" + s, col, scale); seg("lowerarm_" + s, "hand_" + s, col, scale)
            dr.text((ci * CW + 3, ri * CH + 3), "%s %d" % (name, (f - 1) // 2), fill=(200, 200, 200))
    img.save(path)
    return path
