"""Vessra v3 (18/12): base comum — abre o blend do visual novo, corrige o rig (sem smear, capa com 3 ossos, pano do
cotovelo) e dá ajudantes de pose (soco/chute com o membro esticado no plano da tela) e a prévia em palitos."""
import sys, os, math
import bpy
import numpy as np
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/home/ruina/work/scripts")
import v3_posekit as K
from v3_posekit import add, mix, W, C

SRC = "/root/blends6/out/vessra_novo/v_anim.blend"
CAM_YAW, CAM_PITCH = 20.0, 6.0


def view_dirs():
    y, p = math.radians(CAM_YAW), math.radians(CAM_PITCH)
    d = Vector((math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p)))
    right = Vector((d.y, -d.x, 0)).normalized()
    up = right.cross(d).normalized()
    return d, right, up


def open_src():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    arm = bpy.data.objects["Vessra"]
    return arm


# ------------------------------------------------------------------ rig: sem smear, capa em 3 ossos, cotovelo
def fix_rig(arm, log=print):
    for b in arm.data.bones:
        if b.inherit_scale != "FULL":
            log("inherit_scale", b.name, b.inherit_scale, "-> FULL"); b.inherit_scale = "FULL"
    if "capa_3" not in arm.data.bones:
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.data.edit_bones
        c2 = eb["capa_2"]; head, tail = c2.head.copy(), c2.tail.copy()
        mid = head.lerp(tail, 0.5)
        c2.tail = mid
        c3 = eb.new("capa_3"); c3.head = mid; c3.tail = tail; c3.roll = c2.roll; c3.parent = c2
        c3.use_connect = True
        bpy.ops.object.mode_set(mode="OBJECT")
        log("capa_3 criado", tuple(round(x, 3) for x in mid))
    reweight_cape(arm, log)
    reweight_elbows(arm, log)


def _weights(ob):
    gi = {g.index: g.name for g in ob.vertex_groups}
    W_ = []
    for v in ob.data.vertices:
        W_.append({gi[g.group]: g.weight for g in v.groups if g.weight > 0})
    return W_


def _set(ob, vi, wd):
    for nm in list(wd):
        if nm not in ob.vertex_groups: ob.vertex_groups.new(name=nm)
    for nm, w in wd.items():
        g = ob.vertex_groups[nm]
        if w <= 1e-4:
            g.remove([vi])
        else:
            g.add([vi], w, "REPLACE")


def reweight_cape(arm, log):
    """Pesos da capa em degradê ao longo do comprimento (spine_03 -> capa_1 -> capa_2 -> capa_3), em vez de blocos
    com peso 1,0 num osso só: a capa dobra em curva em vez de virar tábua."""
    ob = bpy.data.objects["Vessra_Lenco"]
    B = arm.data.bones
    Mw = arm.matrix_world
    # centros (z) de cada osso da cadeia
    cen = []
    for nm in ("capa_1", "capa_2", "capa_3"):
        b = B[nm]; cen.append((nm, ((Mw @ b.head_local).z + (Mw @ b.tail_local).z) / 2))
    top = (Mw @ B["capa_1"].head_local).z
    MWo = ob.matrix_world
    W_ = _weights(ob); n = 0
    for v in ob.data.vertices:
        wd = W_[v.index]
        c = wd.get("capa_1", 0) + wd.get("capa_2", 0) + wd.get("capa_3", 0)
        if c <= 1e-4: continue
        z = (MWo @ v.co).z
        # funções chapéu entre os centros (capa_1 vale 1 do topo até o centro dela)
        zs = [cz for _, cz in cen]
        w = [0.0, 0.0, 0.0]
        if z >= zs[0]: w[0] = 1.0
        elif z >= zs[1]:
            t = (zs[0] - z) / (zs[0] - zs[1]); w[0], w[1] = 1 - t, t
        elif z >= zs[2]:
            t = (zs[1] - z) / (zs[1] - zs[2]); w[1], w[2] = 1 - t, t
        else: w[2] = 1.0
        # perto do ombro mistura com o tronco (já há spine_03 nesses vértices; o resto é capa)
        new = dict(wd)
        for (nm, _), wi in zip(cen, w): new[nm] = c * wi
        _set(ob, v.index, new); n += 1
    log("capa: pesos em degradê em", n, "vértices")


def reweight_elbows(arm, log):
    """pano junto do cotovelo que estava 100% no braço: mistura com o antebraço numa faixa de 12 cm."""
    B = arm.data.bones; Mw = arm.matrix_world
    for ob in [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm and o.name in ("Vessra_Lenco",)]:
        MWo = ob.matrix_world; W_ = _weights(ob); n = 0
        for s in "lr":
            ua = B["upperarm_" + s]; la = B["lowerarm_" + s]
            S_ = Mw @ ua.head_local; E = Mw @ la.head_local
            ax = (E - S_); L = ax.length; ax.normalize()
            for v in ob.data.vertices:
                wd = W_[v.index]
                if wd.get("upperarm_" + s, 0) < 0.98: continue
                p = MWo @ v.co
                t = (p - S_).dot(ax)
                if t < L - 0.06: continue
                k = min(1.0, (t - (L - 0.06)) / 0.12)
                k = k * k * (3 - 2 * k) * 0.85
                _set(ob, v.index, {"upperarm_" + s: 1 - k, "lowerarm_" + s: k}); n += 1
        log("cotovelo:", ob.name, n, "vértices misturados")


# ------------------------------------------------------------------ ajudantes de pose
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
        full = K.expand([(2 * g + 1, P, *e) for g, P, *e in keys])
        nmax = int(full[-1][0])
        frames = list(range(1, nmax + 1, 2))
        rows.append((name, [(f, K.sample(full, f)) for f in frames]))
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
