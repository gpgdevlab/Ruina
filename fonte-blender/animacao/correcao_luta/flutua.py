import bpy,sys,json
import numpy as np
cid,ent,sai=sys.argv[-3:]; bpy.ops.wm.open_mainfile(filepath=ent)
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); sc=bpy.context.scene; ms=[o for o in bpy.data.objects if o.type=="MESH" and not o.hide_render]
us={}
for o in ms:
    v=np.zeros(len(o.data.loops),int); o.data.loops.foreach_get("vertex_index",v); us[o.name]=np.unique(v)
arm.animation_data_create(); R={}
for a in bpy.data.actions:
    if a.name.startswith(("jump","lobo","vira")) or not any('"calf_l"' in f.data_path for f in a.layers[0].strips[0].channelbags[0].fcurves): continue
    arm.animation_data.action=a
    if a.slots: arm.animation_data.action_slot=a.slots[0]
    f0,f1=map(round,a.frame_range); L=[]
    for x in range(f0,f1+1,2):
        sc.frame_set(x); dg=bpy.context.evaluated_depsgraph_get(); z={}
        for o in ms:
            ev=o.evaluated_get(dg); m=ev.data; c=np.zeros(len(m.vertices)*3); m.vertices.foreach_get("co",c); M=np.array(ev.matrix_world); c=c.reshape(-1,3)[us[o.name]]
            if len(c): z[o.name]=float((c@M[2,:3]+M[2,3]).min())
        L.append(sorted(((round(v,3),k) for k,v in z.items()))[:6])
    R[a.name]=L
json.dump(R,open(sai,"w")); print("OK",cid)
