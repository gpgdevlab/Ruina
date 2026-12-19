import bpy,sys,math
bpy.ops.wm.open_mainfile(filepath="/root/anim3/grael/anim_v3.blend")
arm=bpy.data.objects["Grael"]
act=sys.argv[sys.argv.index("--")+1]; fr=[int(x) for x in sys.argv[sys.argv.index("--")+2].split(",")]
arm.animation_data.action=bpy.data.actions[act]; arm.animation_data.action_slot=bpy.data.actions[act].slots[0]
for f in fr:
    bpy.context.scene.frame_set(f)
    for s in "lr":
        out=[]
        for k in range(1,6):
            pb=arm.pose.bones["chain_%s_%d"%(s,k)]; d=(pb.tail-pb.head).normalized()
            out.append("%3.0f"%math.degrees(math.acos(max(-1,min(1,-d.z)))))
        h=arm.pose.bones["hand_"+s].head
        print(f,s,"hand",tuple(round(x,2) for x in h)," ang",out, "sc",tuple(round(x,2) for x in arm.pose.bones["chain_%s_1"%s].scale))
