import math
"""Retarget CMU BVH -> rig game_engine (rotação no espaço do mundo, alinhando direções de repouso)."""
import bpy
from mathutils import Matrix, Quaternion, Vector

MAP = {
 "Hips": "pelvis", "LowerBack": "spine_01", "Spine": "spine_02", "Spine1": "spine_03",
 "Neck": "neck_01", "Head": "head",
 "LeftShoulder": "clavicle_l", "LeftArm": "upperarm_l", "LeftForeArm": "lowerarm_l", "LeftHand": "hand_l",
 "RightShoulder": "clavicle_r", "RightArm": "upperarm_r", "RightForeArm": "lowerarm_r", "RightHand": "hand_r",
 "LeftUpLeg": "thigh_l", "LeftLeg": "calf_l", "LeftFoot": "foot_l", "LeftToeBase": "ball_l",
 "RightUpLeg": "thigh_r", "RightLeg": "calf_r", "RightFoot": "foot_r", "RightToeBase": "ball_r",
}
# direção de referência do osso de origem: para alguns, usar a direção até um filho específico
SRC_DIR_CHILD = {"Hips": "LowerBack", "Neck": "Head", "Head": None}

def import_bvh(path):
    bpy.ops.import_anim.bvh(filepath=path, global_scale=0.056, rotate_mode="NATIVE", use_fps_scale=False,
                            update_scene_fps=False, update_scene_duration=False)
    return bpy.context.object

def rest_dir(bone):
    return (bone.tail_local - bone.head_local).normalized()

def retarget(src, tgt, frame_start, frame_end, step=1, name="clip", root_scale=None, fps_src=120, fps_out=30,
             keep_root_xy=True, yaw=0.0, finger_curl=None, in_place=False):
    """Gera uma action no armature tgt amostrando src de frame_start a frame_end."""
    sc = bpy.context.scene
    tb = tgt.data.bones; sb = src.data.bones
    # A = rotação mínima que leva a direção de repouso do alvo para a da origem
    A = {}
    for s, t in MAP.items():
        if s == "Hips":
            ds = (sb["LowerBack"].head_local - sb["Hips"].head_local)
            ds = Vector((0, 0, 1)) if ds.length < 1e-4 else ds.normalized()
            A[t] = Quaternion()  # pelvis: só delta
            continue
        A[t] = rest_dir(tb[t]).rotation_difference(rest_dir(sb[s]))
    if root_scale is None:
        hs = sb["LeftUpLeg"].head_local.z - sb["LeftFoot"].head_local.z
        ht = tb["thigh_l"].head_local.z - tb["foot_l"].head_local.z
        root_scale = ht / hs
    order = [b.name for b in tgt.data.bones]  # bones vêm em ordem de hierarquia (pais antes)
    act = bpy.data.actions.new(name)
    tgt.animation_data_create(); tgt.animation_data.action = act
    for pb in tgt.pose.bones: pb.rotation_mode = "QUATERNION"
    src_rest_hips = sb["Hips"].head_local.copy()
    tgt_rest_pelvis = tb["pelvis"].head_local.copy()
    ratio = fps_src / fps_out
    nframes = int((frame_end - frame_start) / ratio) + 1
    first_root = None
    prevq = {}
    if yaw == "auto" or isinstance(yaw, tuple):
        if yaw == "auto":
            sc.frame_set(int(frame_start))
            r = src.pose.bones["RightUpLeg"].head - src.pose.bones["LeftUpLeg"].head
            f = Vector((0, 0, 1)).cross(r)
        elif yaw[0] == "travel":  # ("travel", osso, f0, f1, sinal): deslocamento vira frente (-1) ou trás (+1)
            _, bone_s, t0, t1, sgn = yaw
            sc.frame_set(int(t0)); p0 = src.pose.bones[bone_s].head.copy()
            sc.frame_set(int(t1)); f = (src.pose.bones[bone_s].head - p0) * (-sgn)
        else:  # ("strike", osso, frame do pico): alinha a direção do golpe com a frente
            _, bone_s, pk = yaw
            sc.frame_set(int(pk))
            f = src.pose.bones[bone_s].head - src.pose.bones["Spine1"].head
        yaw = -math.pi / 2 - math.atan2(f.y, f.x)
    Qyaw = Quaternion((0, 0, 1), yaw)
    # altura: tornozelo mais baixo do clipe = chão da origem
    foot_min = 1e9
    for i in range(nframes):
        f = frame_start + i * ratio
        sc.frame_set(int(f))
        for fb in ("LeftFoot", "RightFoot"):
            foot_min = min(foot_min, src.pose.bones[fb].head.z)
    t_foot_z = min(tb["foot_l"].head_local.z, tb["foot_r"].head_local.z)
    for i in range(nframes):
        f = frame_start + i * ratio
        sc.frame_set(int(f), subframe=f - int(f))
        desired = {}
        for s, t in MAP.items():
            psb = src.pose.bones[s]
            R_s0 = sb[s].matrix_local.to_quaternion()
            R_s = psb.matrix.to_quaternion()
            D = Qyaw @ R_s @ R_s0.inverted()
            R_t0 = tb[t].matrix_local.to_quaternion()
            desired[t] = D @ A[t] @ R_t0
        # converte rotações desejadas (espaço do armature) para locais
        posemat = {}
        for bn in order:
            bone = tb[bn]; pb = tgt.pose.bones[bn]
            if bn in desired:
                rot_arm = desired[bn]
            else:
                # osso não mapeado: herda rotação do pai (mantém pose relativa de repouso)
                par = bone.parent
                if par is None:
                    rot_arm = bone.matrix_local.to_quaternion()
                else:
                    rest_rel = par.matrix_local.to_quaternion().inverted() @ bone.matrix_local.to_quaternion()
                    rot_arm = posemat[par.name] @ rest_rel
            if bone.parent:
                par = bone.parent
                rest_rel = par.matrix_local.to_quaternion().inverted() @ bone.matrix_local.to_quaternion()
                basis = (posemat[par.name] @ rest_rel).inverted() @ rot_arm
            else:
                basis = bone.matrix_local.to_quaternion().inverted() @ rot_arm
            if bn in prevq and basis.dot(prevq[bn]) < 0:
                basis = -basis
            prevq[bn] = basis.copy()
            if finger_curl and bn in finger_curl:
                basis = finger_curl[bn]
                rot_arm = (posemat[bone.parent.name] @ (bone.parent.matrix_local.to_quaternion().inverted() @ bone.matrix_local.to_quaternion())) @ basis
                pb.rotation_quaternion = basis
                pb.keyframe_insert("rotation_quaternion", frame=i + 1, group=bn)
            elif bn in desired or bone.parent is None:
                pb.rotation_quaternion = basis
                pb.keyframe_insert("rotation_quaternion", frame=i + 1, group=bn)
            posemat[bn] = rot_arm
        # translação da raiz (pelvis)
        hips_now = src.pose.bones["Hips"].head  # espaço do armature src
        delta = Qyaw @ ((hips_now - src_rest_hips) * root_scale)
        delta.z = t_foot_z + (hips_now.z - foot_min) * root_scale - tgt_rest_pelvis.z
        if first_root is None: first_root = delta.copy()
        if not keep_root_xy:
            delta.x -= first_root.x; delta.y -= first_root.y
        if in_place:
            delta.x = 0.0; delta.y = 0.0
        pb = tgt.pose.bones["pelvis"]
        rest_q = tb["pelvis"].matrix_local.to_quaternion()
        pb.location = rest_q.inverted() @ delta
        pb.keyframe_insert("location", frame=i + 1, group="pelvis")
    act.use_fake_user = True
    return act


def loop_blend(act, K):
    """Faz o clipe fechar em loop: os K primeiros frames viram uma mistura da cauda
    (frames n..n+K) com o início, e o clipe é cortado em n frames."""
    fcs = {}
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    cb = action_get_channelbag_for_slot(act, act.slots[0])
    for fc in cb.fcurves:
        fcs.setdefault(fc.data_path, {})[fc.array_index] = fc
    total = None
    for path, comps in fcs.items():
        n_all = len(comps[0].keyframe_points)
        total = n_all
        n = n_all - K
        vals = [[comps[c].keyframe_points[i].co[1] for c in sorted(comps)] for i in range(n_all)]
        isq = path.endswith("rotation_quaternion")
        new = [list(v) for v in vals[:n]]
        for j in range(K):
            w = j / K
            a = vals[n + j]; b = vals[j]
            if isq and sum(x * y for x, y in zip(a, b)) < 0:
                a = [-x for x in a]
            m = [ (1 - w) * x + w * y for x, y in zip(a, b)]
            if isq:
                L = sum(x * x for x in m) ** 0.5
                m = [x / L for x in m]
            new[j] = m
        for ci, c in enumerate(sorted(comps)):
            fc = comps[c]
            for i in range(n):
                fc.keyframe_points[i].co[1] = new[i][ci]
                fc.keyframe_points[i].handle_left[1] = new[i][ci]
                fc.keyframe_points[i].handle_right[1] = new[i][ci]
            for i in range(n_all - 1, n - 1, -1):
                fc.keyframe_points.remove(fc.keyframe_points[i])
            fc.update()
