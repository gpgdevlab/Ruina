"""Saltos de mão/pé/bacia na tela direto do blend (sem render). uso: v3_saltos_blend.py -- <blend> acao1,acao2"""
import sys, bpy, math
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; bl = a[0]; acts = a[1].split(",")
bpy.ops.wm.open_mainfile(filepath=bl)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; sc = bpy.context.scene
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.visible_get()]
y, p = math.radians(20), math.radians(6)
d = Vector((math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p)))
right = Vector((d.y, -d.x, 0)).normalized(); up = right.cross(d).normalized()
B = {"hand_l": "hand_l", "hand_r": "hand_r", "foot_l": "foot_l", "foot_r": "foot_r", "pelvis": "pelvis"}
for an in acts:
    act = bpy.data.actions[an]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1]); prev = None; out = []
    for f in range(f0, f1 + 1, 2):
        arm.location.z = 0.0; sc.frame_set(f); cur = {}
        if not an.startswith("jump"):
            arm.location.z = -float(S.mesh_points(meshes)[:, 2].min()); sc.frame_set(f)
        for k, b in B.items():
            pb = arm.pose.bones[b]
            w = arm.matrix_world @ ((pb.head + pb.tail) / 2 if k != "pelvis" else pb.head)
            cur[k] = (w.dot(right) * 63, w.dot(up) * 63)
        if prev:
            m = max(((math.hypot(cur[k][0] - prev[k][0], cur[k][1] - prev[k][1]), k) for k in B))
            out.append("%d:%s%.1f" % ((f - f0) // 2, "*" if m[0] > 10 else "", m[0]) + ("" if m[0] <= 10 else m[1][0] + m[1][-1]))
        prev = cur
    print(an, " ".join(out))
