import bpy,sys
cid,acao,i=sys.argv[-3],sys.argv[-2],int(sys.argv[-1])
p=rf"C:\home\claude\v4\novos\corr\b3n\{cid}.blend"; bpy.ops.wm.open_mainfile(filepath=p)
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); a=bpy.data.actions[acao]
arm.animation_data_create(); arm.animation_data.action=a; arm.animation_data.action_slot=a.slots[0]; sc=bpy.context.scene
f0=round(a.frame_range[0]); fa,fm,fb=f0+2*(i-1),f0+2*i,f0+2*(i+1); L=["thigh_r","calf_r","foot_r","ball_r"]
def pose(f): sc.frame_set(f); return {b:(arm.pose.bones[b].rotation_quaternion.copy(),arm.pose.bones[b].location.copy()) for b in L}
A,Bq=pose(fa),pose(fb)
for b in L:
    pb=arm.pose.bones[b]; pb.rotation_quaternion=A[b][0].slerp(Bq[b][0],.5); pb.location=A[b][1].lerp(Bq[b][1],.5)
    pb.keyframe_insert("rotation_quaternion",frame=fm); pb.keyframe_insert("location",frame=fm)
bpy.ops.wm.save_mainfile(); print("MEIO OK",fa,fm,fb)
