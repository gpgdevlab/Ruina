import bpy
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/thallow/t_anim.blend")
B=bpy.data.objects["Thallow"].data.bones
for n in ["pelvis","spine_03","neck_01","head","upperarm_l","lowerarm_l","hand_l","upperarm_r","hand_r","thigh_l","calf_l","foot_l","ball_l","thigh_r","foot_r"]:
    b=B[n]; print(n, tuple(round(x,3) for x in b.head_local), round(b.length,3))
