import bpy, sys
sys.path.insert(0, "/home/ruina/work/scripts")
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/ogrum/o_final.blend")
from ogrum_anim_core import *
arm = bpy.data.objects["Ogrum"]; rig = Rig(arm)
for b in ("upperarm_l","upperarm_r","clavicle_l","neck_01","head","thigh_l","foot_l","ball_l","hand_r"):
    print(b, C(rig.H0[b]), rig.H0[b])
print(rig.len)
P = extract(rig, "idle", 1); print("IDLE", P)
for a in ("jab","cross","kick_round"):
    act=bpy.data.actions[a]; print(a, act.frame_range[:], dict(act.items()) if act.keys() else "")
print(dict(bpy.data.actions["special"].items()))
print("fps", bpy.context.scene.render.fps)
