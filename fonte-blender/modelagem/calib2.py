import sys,bpy,math
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--")+1])
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]; PB=arm.pose.bones; sc=bpy.context.scene
for an,f in [("idle",1),("jab",7),("cross",11),("kick_round",23),("block",3)]:
  act=bpy.data.actions[an]; arm.animation_data.action=act; arm.animation_data.action_slot=act.slots[0]; sc.frame_set(f)
  for s in "lr":
    up=PB["upperarm_"+s]; lo=PB["lowerarm_"+s]
    rel=up.matrix.to_3x3().inverted()@lo.matrix.to_3x3(); rest=up.bone.matrix_local.to_3x3().inverted()@lo.bone.matrix_local.to_3x3()
    e=(rest.inverted()@rel).to_quaternion(); sw=e.to_swing_twist('Y')
    ax,ang=sw[0].to_axis_angle()
    # ângulo geométrico entre braço e antebraço
    A=up.head;B=lo.head;C=PB["hand_"+s].head; geo=math.degrees((B-A).angle(C-B))
    print(an,f,s,"swing eixo(x,z)=(%.2f,%.2f) %.0fg twist %.0fg | dobra geom %.0fg"%(ax.x,ax.z,math.degrees(ang),math.degrees(sw[1]),geo))
