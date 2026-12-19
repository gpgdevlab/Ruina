"""teste rápido no blend (sem render): saltos de mão/pé/bacia na tela entre desenhos. python rapido.py -- blend a,b"""
import sys, bpy, numpy as np
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
d, right, up = S.view_dirs(); sc = bpy.context.scene
B = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
def pts():
    dg = bpy.context.evaluated_depsgraph_get(); m = 1e9
    for o in meshes:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); n = len(me.vertices); co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co); M = np.array(oe.matrix_world); z = (co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])[:, 2].min()
        m = min(m, z); oe.to_mesh_clear()
    return m
for an in a[1].split(","):
    act = bpy.data.actions[an]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    fr = []
    for f in range(1, int(act.frame_range[1]) + 1, 2):
        sc.frame_set(f); zs = 0 if an.startswith("jump") else -pts()
        fr.append({b: np.array([arm.pose.bones[b].head.dot(right), (arm.pose.bones[b].head.z + zs) * up.z + arm.pose.bones[b].head.dot(up) - arm.pose.bones[b].head.z * up.z]) * 63 for b in B})
    js = []
    for k in range(1, len(fr)):
        b = max(B, key=lambda b: np.linalg.norm(fr[k][b] - fr[k - 1][b])); js.append((round(float(np.linalg.norm(fr[k][b] - fr[k - 1][b])), 1), b, k))
    js.sort(reverse=True); print(an, js[:4])
