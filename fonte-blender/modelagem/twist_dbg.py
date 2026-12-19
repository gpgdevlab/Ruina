import sys,bpy,math
a=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=a[0])
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]; PB=arm.pose.bones; sc=bpy.context.scene
act=bpy.data.actions[a[1]]; arm.animation_data.action=act; arm.animation_data.action_slot=act.slots[0]
for f in range(int(act.frame_range[0]),int(act.frame_range[1])+1):
  sc.frame_set(f); out=[]
  for s in "lr":
    up=PB["thigh_"+s]; lo=PB["calf_"+s]
    rel=up.matrix.to_3x3().inverted()@lo.matrix.to_3x3(); rest=up.bone.matrix_local.to_3x3().inverted()@lo.bone.matrix_local.to_3x3()
    sw,tw=(rest.inverted()@rel).to_quaternion().to_swing_twist("Y"); ax,ang=sw.to_axis_angle()
    geo=math.degrees((lo.head-up.head).angle(lo.tail-lo.head))
    out.append("%s: dobra %.0f tor %.0f sw(%.2f,%.2f,%.2f)"%(s,geo,math.degrees(tw),ax.x,ax.y,ax.z))
  print("f%02d"%f," | ".join(out))
