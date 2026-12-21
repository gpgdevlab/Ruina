import bpy,sys,json,math
from mathutils import Vector
cid,ent,sai=sys.argv[-3:]; bpy.ops.wm.open_mainfile(filepath=ent)
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); B=arm.pose.bones; db=arm.data.bones; sc=bpy.context.scene
for o in bpy.data.objects:
    if o is not arm: o.hide_viewport=True
arm.animation_data_create(); R={}
def dobra(l):   # + dobra certa (canela para trás da coxa); - joelho invertido. cotovelo: o mesmo, com a palma da frente
    H,K,A=B["thigh_"+l].head,B["calf_"+l].head,B["foot_"+l].head; a=(K-H).normalized(); c=(A-K).normalized()
    fr=((B["thigh_"+l].matrix@db["thigh_"+l].matrix_local.inverted()).to_3x3()@Vector((0,-1,0))); return round(math.degrees(math.atan2(-(c.dot((fr-a*fr.dot(a)).normalized())),c.dot(a))),1)
for a in bpy.data.actions:
    if not a.layers or not any('"calf_l"' in f.data_path for f in a.layers[0].strips[0].channelbags[0].fcurves): continue
    arm.animation_data.action=a
    if a.slots: arm.animation_data.action_slot=a.slots[0]
    f0,f1=map(round,a.frame_range); R[a.name]=[]
    for x in range(f0,f1+1,2): sc.frame_set(x); R[a.name].append([dobra("l"),dobra("r")])
json.dump(R,open(sai,"w")); print("OK")
