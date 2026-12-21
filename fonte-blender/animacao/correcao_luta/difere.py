import bpy,sys,json
import numpy as np
cid=sys.argv[-1]; O=[]
for p in("b3","b3n"):
    bpy.ops.wm.open_mainfile(filepath=f"corr/{p}/{cid}.blend"); arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones); sc=bpy.context.scene
    for o in bpy.data.objects:
        if o is not arm: o.hide_viewport=True
    R={}; arm.animation_data_create()
    for a in bpy.data.actions:
        if not a.layers or not any('"calf_l"' in f.data_path for f in a.layers[0].strips[0].channelbags[0].fcurves): continue
        arm.animation_data.action=a
        if a.slots: arm.animation_data.action_slot=a.slots[0]
        f0,f1=map(round,a.frame_range)
        for i,x in enumerate(range(f0,f1+1,2)): sc.frame_set(x); R[a.name,i]=np.array([list(b.head)+list(b.tail)+[v*.1 for v in b.matrix.col[0][:3]] for b in arm.pose.bones])
    O.append(R)
L=[[a,i] for (a,i),m in O[1].items() if (a,i) not in O[0] or np.abs(m-O[0][a,i]).max()>.002]
json.dump(L,open(f"corr/dif/{cid}.json","w")); from collections import Counter; print("DIF",cid,len(L),dict(Counter(a for a,_ in L)))
