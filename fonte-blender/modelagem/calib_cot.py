import sys,bpy,math
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--")+1])
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]; PB=arm.pose.bones; sc=bpy.context.scene
from collections import Counter
for s in "lr":
  for j,(p,c) in {"cot":("upperarm_","lowerarm_"),"joe":("thigh_","calf_")}.items():
    h=Counter()
    for act in bpy.data.actions:
      arm.animation_data.action=act; arm.animation_data.action_slot=act.slots[0]
      f0,f1=map(int,act.frame_range)
      for f in range(f0,f1+1,2):
        sc.frame_set(f); up=PB[p+s]; lo=PB[c+s]
        rel=up.matrix.to_3x3().inverted()@lo.matrix.to_3x3(); rest=up.bone.matrix_local.to_3x3().inverted()@lo.bone.matrix_local.to_3x3()
        ax,ang=(rest.inverted()@rel).to_quaternion().to_axis_angle(); ang=math.degrees(ang)
        if ang>20: h[("x+" if ax.x>0 else "x-", "z+" if ax.z>0 else "z-", round(ang,-1))]+=1
    print(j,s,sorted(h.items())[:40])
