import bpy,sys,json,math
cid,ent,sai=sys.argv[-3:]; bpy.ops.wm.open_mainfile(filepath=ent)
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); B=arm.pose.bones; db=arm.data.bones; sc=bpy.context.scene
for o in bpy.data.objects:
    if o is not arm: o.hide_viewport=True
FORA={"idle","walk_fwd","walk_back","victory","intro","hit_high","hit_low","block","knockdown","getup","crouch","crouch_down","crouch_block","jump","passinho"}
def ang(a,b): return math.degrees(a.angle(b)) if a.length>1e-6 and b.length>1e-6 else 0
r0={l:ang(db["foot_"+l].head_local-db["calf_"+l].head_local,db["ball_"+l].head_local-db["foot_"+l].head_local) for l in"lr"}
arm.animation_data_create(); R={}
def q():
    o={}
    for l in"lr":
        K,A,D,T,H=[arm.matrix_world@v for v in(B["calf_"+l].head,B["foot_"+l].head,B["ball_"+l].head,B["ball_"+l].tail,B["thigh_"+l].head)]
        f=D-A; c=A-K; k=(K-H)-(K-H).project(A-K); fp=f-f.project(c); lat=math.degrees(math.asin(max(-1,min(1,((B["foot_"+l].matrix.to_3x3()@db["foot_"+l].matrix_local.to_3x3().inverted()).col[0]).normalized().z))))
        o[l]=[round(v,3) for v in(ang(c,f)-r0[l],ang(k,fp) if k.length>.06 and fp.length>.07 else 0,D.x,-D.y,D.z,A.z,math.degrees(math.atan2(f.x,-f.y)),lat,T.z)]
    return o
for a in bpy.data.actions:
    if a.name in FORA or not any('"calf_l"' in f.data_path for f in a.layers[0].strips[0].channelbags[0].fcurves): continue
    arm.animation_data.action=a
    if a.slots: arm.animation_data.action_slot=a.slots[0]
    f0,f1=map(round,a.frame_range); R[a.name]=[]
    for x in range(f0,f1+1,2): sc.frame_set(x); R[a.name].append(q())
i=bpy.data.actions["idle"]; arm.animation_data.action=i
if i.slots: arm.animation_data.action_slot=i.slots[0]
sc.frame_set(round(i.frame_range[0])); R["_idle"]=q(); json.dump(R,open(sai,"w")); print("OK")
