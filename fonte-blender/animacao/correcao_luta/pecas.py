import bpy,sys
import numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
for o in bpy.data.objects:
    if o.type=="MESH" and not o.hide_render:
        c=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",c); c=c.reshape(-1,3); w={}
        vg={g.index:g.name for g in o.vertex_groups}
        for v in o.data.vertices:
            for g in v.groups: w[vg[g.group]]=w.get(vg[g.group],0)+g.weight
        if c[:,1].max()>.12 and max(w,key=w.get) in("head","spine_03","pelvis","neck_01","spine_02","spine_01") : print("PECA",o.name,len(c),c.min(0).round(2),c.max(0).round(2),sorted(w,key=w.get)[-2:])
