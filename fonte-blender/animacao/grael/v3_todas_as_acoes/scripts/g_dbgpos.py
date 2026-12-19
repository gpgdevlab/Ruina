import bpy,sys
bpy.ops.wm.open_mainfile(filepath="/root/anim3/grael/anim_v3.blend")
arm=bpy.data.objects["Grael"]
a=sys.argv[sys.argv.index("--")+1]; fr=[int(x) for x in sys.argv[sys.argv.index("--")+2].split(",")]
arm.animation_data.action=bpy.data.actions[a]; arm.animation_data.action_slot=bpy.data.actions[a].slots[0]
C=lambda v:(round(-v.y,2),round(v.x,2),round(v.z,2))
for f in fr:
    bpy.context.scene.frame_set(f); P=arm.pose.bones
    print(f,{b:C(P[b].head) for b in ["upperarm_r","lowerarm_r","hand_r","upperarm_l","hand_l","head","pelvis","foot_r","foot_l"]})
