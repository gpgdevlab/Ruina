import bpy, numpy as np
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/ogrum/o_final.blend")
arm=bpy.data.objects["Ogrum"]; o=bpy.data.objects["Body"]
gn={g.index:g.name for g in o.vertex_groups}
for bn in ("thigh_l","calf_l"):
    b=arm.data.bones[bn]; h=b.head_local; t=b.tail_local; ax=(t-h).normalized()
    ds=[];fr=[]
    for v in o.data.vertices:
        if not v.groups: continue
        g=max(v.groups,key=lambda g:g.weight)
        if gn[g.group]!=bn or g.weight<0.8: continue
        p=v.co-h; s=p.dot(ax); r=(p-ax*s)
        ds.append((round(s/(t-h).length,1), r.length, -r.y))
    import collections
    D=collections.defaultdict(list)
    for s,r,fy in ds: D[s].append((r,fy))
    for s in sorted(D): print(bn, s, "rmax %.3f frente %.3f"%(max(r for r,_ in D[s]), max(f for _,f in D[s])))
av=bpy.data.objects["Avental"]
co=np.array([v.co[:] for v in av.data.vertices])
for z in (1.0,0.9,0.8,0.7,0.6,0.5):
    m=(abs(co[:,2]-z)<0.03)&(abs(co[:,0])<0.1)
    print("avental z",z,"y min/max", co[m,1].min().round(3), co[m,1].max().round(3))
