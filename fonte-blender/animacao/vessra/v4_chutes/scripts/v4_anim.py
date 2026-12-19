"""Vessra v4 (19/12, chutes refeitos; resto = v3): monta /root/anim3/vessra/anim_v3.blend a partir do blend do visual novo.
uso: ~/bvenv/bin/python v3_anim.py [-- --only a,b --out arquivo.blend]
Todas as 23 ações são recriadas do zero com as poses de v3_poses.py (nenhuma camada por cima das chaves antigas).
Só chaves de rotação e a posição da bacia: escala 1,0 em todos os ossos e quadros (sem smear)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector, Quaternion
import v3_lib as L, v3_posekit as K, v4_poses as PZ

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d=None):
    return ARGS[ARGS.index("--" + n) + 1] if "--" + n in ARGS else d
ONLY = arg("only", "")
ONLY = ONLY.split(",") if ONLY else []
OUT = arg("out", "/root/anim4/vessra/anim_v4.blend")

arm = L.open_src()
sc = bpy.context.scene
L.fix_rig(arm)
rig = K.Rig(arm)
h = L.Helper(rig)
M = PZ.moves(h)
LOOP = {"idle", "walk_fwd", "walk_back", "crouch"}
# (v4) folga da ponta da capa acima do chão só nas ações novas onde a franja deitada soltava fios na tela
CLR_ACAO = {"crouch_kick": {"capa_3": float(arg("clr_ck", "0.05"))}}
SPECIAL_LANCAR = 6          # quadro do jogo (15 fps): 3a batida
BATIDAS = (2, 4, 6)


def to_src(keys):
    return [(int(round(2 * g + 1)), P, *e) for g, P, *e in keys]


def key_bone_scale(act, bone, fn):
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    pb = arm.pose.bones[bone]; n = int(round(act.frame_range[1]))
    for f in range(1, n + 1):
        pb.scale = fn(f); pb.keyframe_insert("scale", frame=f, group=bone)


def key_bone_rot(act, bone, fn):
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    pb = arm.pose.bones[bone]; pb.rotation_mode = "QUATERNION"
    n = int(round(act.frame_range[1])); prev = None
    for f in range(1, n + 1):
        q = fn(f)
        if prev is not None and q.dot(prev) < 0: q = -q
        prev = q; pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f, group=bone)


def cape_dynamics(act, loop=False, vel_extra=(0, 0, 0), air=False, clr_extra=None):
    """capa em 3 ossos (capa_1 -> capa_2 -> capa_3): mola amortecida puxando para baixo (gravidade), arrasto do
    movimento da bacia, atraso crescente na ponta; o chão limita (menos no ar, onde a capa esvoaça para trás)."""
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    n = int(round(act.frame_range[1])); frames = list(range(1, n + 1))
    down = Vector((0, 0, -1)); back = Vector((0, 1, 0)); ve = Vector(vel_extra)
    som = bpy.data.objects["Vessra_Lenco"]
    cfg = (("capa_1", 0.40, 0.26, 0.42), ("capa_2", 0.55, 0.21, 0.37), ("capa_3", 0.62, 0.17, 0.33))
    AIRB = {"capa_1": 0.12, "capa_2": 0.32, "capa_3": 0.56}   # no ar: cada gomo vai mais para trás (curva de bandeira)
    CLR = dict(clr_extra or {})   # a franja da ponta fica um pouco acima do chão (deitada, os fios se separavam na tela)
    PHA = {"capa_1": 0.0, "capa_2": 1.1, "capa_3": 2.2}
    for bn, g, k, c in cfg:
        pb = arm.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
        rel = pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local
        gi = som.vertex_groups[bn].index; mli = pb.bone.matrix_local.inverted(); smp = []
        for vv in som.data.vertices:
            for gg in vv.groups:
                if gg.group == gi and gg.weight > 0.45: smp.append(mli @ (som.matrix_world @ vv.co)); break
        smp = np.array([tuple(x) for x in smp[::max(1, len(smp) // 400)]]) if smp else np.zeros((1, 3))
        d = None; v = Vector((0, 0, 0)); hp = None; hv = Vector((0, 0, 0)); out = {}
        for pas in range(2 if loop else 1):
            for f in frames:
                sc.frame_set(f)
                Mx = pb.parent.matrix @ rel
                wr = Mx.col[1].xyz.normalized()
                hip = arm.pose.bones["pelvis"].head.copy()
                vel = (hip - hp) if hp is not None else Vector((0, 0, 0)); vel += ve
                acc_h = vel - hv; hv = vel; hp = hip
                if air:
                    bb = AIRB[bn]
                    fl = math.radians(10 + 6 * (bb > 0.4)) * math.sin(2 * math.pi * f / 9.0 - PHA[bn])
                    gd = (down * (1 - bb) + back * bb).normalized()
                    gd = Quaternion((1, 0, 0), fl) @ gd
                    g_ = min(0.85, g + 0.2)
                else:
                    gd = down; g_ = g
                tgt = (wr * (1 - g_) + gd * g_ - vel * 3.2 - acc_h * 4.0).normalized()
                if d is None: d = tgt.copy()
                v = v + (tgt - d) * k - v * c
                d = (d + v).normalized()
                R = Mx.to_quaternion().normalized()
                ql = R.inverted() @ wr.rotation_difference(d) @ R
                if not air:
                    Mn = np.array(Mx)
                    def zlow(q):
                        Mq = Mn @ np.array(q.to_matrix().to_4x4())
                        return float((smp @ Mq[2, :3] + Mq[2, 3]).min())
                    clr = CLR.get(bn, 0.02)
                    if zlow(ql) < clr:
                        best = None; bz = (-9.0, None)
                        for st in range(1, 37):
                            for sg in (1, -1):
                                for ax in ((1, 0, 0), (0, 0, 1)):
                                    q2 = ql @ Quaternion(ax, sg * st * math.radians(5))
                                    z2 = zlow(q2)
                                    if z2 > bz[0]: bz = (z2, q2)
                                    if z2 >= clr: best = q2; break
                                if best is not None: break
                            if best is not None: break
                        if best is None: best = bz[1]
                        if best is not None:
                            ql = best; d = (R @ ql @ Vector((0, 1, 0))).normalized(); v *= 0.3
                out[f] = ql
                pb.rotation_quaternion = ql      # o osso filho já vê este quadro
        prev = None
        for f in frames:
            q = out[f]
            if prev is not None and q.dot(prev) < 0: q = -q
            prev = q; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group=bn)


def main():
    done = []
    for name, keys in M.items():
        if ONLY and name not in ONLY: continue
        extra = None
        if name in ("walk_fwd", "walk_back"): pass
        K.make_action(rig, name, to_src(keys), trim=1 if name in LOOP else 0)
        done.append(name)
    for name, back in (("walk_fwd", False), ("walk_back", True)):
        if ONLY and name not in ONLY: continue
        ex = PZ.walk_extra(back)
        K.make_action(rig, name, [(1, PZ.G), (31, PZ.G)], extra=ex, trim=1)
        done.append(name)
    for name in done:
        act = bpy.data.actions[name]
        for k in list(act.keys()): del act[k]
        key_bone_scale(act, "adaga", lambda f: (1, 1, 1))
        if name == "victory":
            def spin(f):
                if f < 13 or f > 29: return Quaternion()
                t = (f - 13) / 16.0
                return Quaternion((0, 1, 0), 2 * 2 * math.pi * (t * t * (3 - 2 * t)))
            key_bone_rot(act, "adaga", spin)
        if name == "special":
            act["evento"] = {"lancar": SPECIAL_LANCAR}
        if name.startswith("jump"): act["chao"] = "livre"
        if name == "getup": act["origem_de"] = "knockdown"
        cape_dynamics(act, loop=name in LOOP, air=name.startswith("jump"),
                      vel_extra={"walk_fwd": (0, -0.012, 0), "walk_back": (0, 0.008, 0)}.get(name, (0, 0, 0)),
                      clr_extra=CLR_ACAO.get(name))
        act.use_fake_user = True
        print("ACT", name, tuple(act.frame_range), dict(act.items()) if act.keys() else "", flush=True)
    arm.animation_data.action = None
    # escala 1,0 em tudo: nenhuma curva de escala fora a da adaga (fixa em 1)
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    bad = 0
    for a in bpy.data.actions:
        if not a.slots: continue
        cb = action_get_channelbag_for_slot(a, a.slots[0])
        if cb is None: continue
        for c in list(cb.fcurves):
            if c.data_path.endswith(".scale"):
                if any(abs(kp.co[1] - 1.0) > 1e-6 for kp in c.keyframe_points): bad += 1
    print("CURVAS_ESCALA_DIFERENTES_DE_1", bad)
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("V3_ANIM OK", OUT)


main()
