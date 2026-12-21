import bpy,sys,json,math
from mathutils import Vector
cid,ent,sai=sys.argv[-3:]; bpy.ops.wm.open_mainfile(filepath=ent)
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); B=arm.pose.bones; db=arm.data.bones; sc=bpy.context.scene
for o in bpy.data.objects:
    if o is not arm: o.hide_viewport=True
arm.animation_data_create(); R={}
MASSA=[("pelvis",.14),("spine_02",.18),("spine_03",.18),("head",.08),("thigh_l",.1),("thigh_r",.1),("calf_l",.06),("calf_r",.06),("upperarm_l",.05),("upperarm_r",.05)]
def yaw(n):   # para onde a frente do osso aponta, visto de cima
    m=(B[n].matrix@db[n].matrix_local.inverted()).to_3x3(); f=m@Vector((0,-1,0)); return round(math.degrees(math.atan2(f.x,-f.y)),1)
def dob(a,b): # dobra entre dois ossos em relação ao repouso
    q=(B[b].matrix@db[b].matrix_local.inverted()).to_quaternion()@(B[a].matrix@db[a].matrix_local.inverted()).to_quaternion().inverted(); g=math.degrees(q.angle); return round(360-g if g>180 else g,1)
def q():
    cm=sum(((B[n].head+B[n].tail)/2*w for n,w in MASSA),Vector()); e=B["spine_03"].tail-B["pelvis"].head
    return dict(yp=yaw("pelvis"),yt=yaw("spine_03"),dob=dob("pelvis","spine_03"),pes=dob("spine_03","head"),inc=round(math.degrees(math.atan2(-e.y,e.z)),1),lado=round(math.degrees(math.atan2(e.x,e.z)),1),cm=round(-cm.y,3),pel=[round(-B["pelvis"].head.y,3),round(B["pelvis"].head.z,3)],ml=[round(-B["hand_l"].head.y,3),round(B["hand_l"].head.z,3)],mr=[round(-B["hand_r"].head.y,3),round(B["hand_r"].head.z,3)],bl=[round(-B["ball_l"].head.y,3),round(B["ball_l"].head.z,3)],br=[round(-B["ball_r"].head.y,3),round(B["ball_r"].head.z,3)])
for n in "idle jab cross kick_front kick_round crouch_punch crouch_kick jump_punch jump_kick".split():
    a=bpy.data.actions.get(n)
    if not a: continue
    arm.animation_data.action=a
    if a.slots: arm.animation_data.action_slot=a.slots[0]
    f0,f1=map(round,a.frame_range); R[n]=[]
    for x in range(f0,f1+1,2): sc.frame_set(x); R[n].append(q())
json.dump(R,open(sai,"w")); print("OK")
