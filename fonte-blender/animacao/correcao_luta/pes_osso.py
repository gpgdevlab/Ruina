import bpy,sys,json,math
from mathutils import Vector
cid,ent,sai=sys.argv[sys.argv.index("--")+1:]; bpy.ops.wm.open_mainfile(filepath=ent)
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); B=arm.pose.bones; sc=bpy.context.scene
def ang(a,b): return math.degrees(a.angle(b)) if a.length>1e-6 and b.length>1e-6 else 0
R={}
db=arm.data.bones
def med(H,l):
    c=H["foot_"+l][0]-H["calf_"+l][0]; f=H["ball_"+l][0]-H["foot_"+l][0]; t=H["ball_"+l][1]-H["ball_"+l][0]; th=H["calf_"+l][0]-H["thigh_"+l][0]
    fp=f-f.project(c); k=th-th.project(c)            # k aponta para a frente do joelho dobrado
    return c,f,t,k,fp,ang(th,c)
REST={}
for l in "lr":
    H={b.name:(b.head_local.copy(),b.tail_local.copy()) for b in db}; c,f,t,k,fp,j=med(H,l); REST[l]=(ang(c,f),ang(f,t))
arm.animation_data_create()
for a in bpy.data.actions:
    if a.name not in("idle","walk_fwd","walk_back","jab","cross","kick_front","kick_round","hit_high","hit_low","block","knockdown","getup","crouch","crouch_down","crouch_block","crouch_punch","crouch_kick","jump","jump_kick","jump_punch","victory","special"): continue
    arm.animation_data.action=a
    if a.slots: arm.animation_data.action_slot=a.slots[0]
    f0,f1=a.frame_range; n=0; x=f0; L=[]
    while x<=f1+.01:
        sc.frame_set(int(x)); H={b.name:(arm.matrix_world@b.head,arm.matrix_world@b.tail) for b in B}; o={}
        for l in "lr":
            c,f,t,k,fp,j=med(H,l)
            s=B["foot_"+l].matrix.to_3x3()
            o[l]=dict(flex=round(ang(c,f)-REST[l][0]),dedo=round(ang(f,t)-REST[l][1]),joelho=round(j),giro=round(ang(k,fp)) if j>25 else 0,sola=round(math.degrees(math.asin(max(-1,min(1,(f.normalized()).z))))),z=round(H["foot_"+l][0].z,3),zb=round(H["ball_"+l][0].z,3),zp=round(H["ball_"+l][1].z,3))
        L.append(o); x+=2
    R[a.name]=L
json.dump({"rest":REST,"a":R},open(sai,"w")); print("PES OK",cid)
