import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/calyx/anim.blend")
o=bpy.data.objects["saia"]; names=[g.name for g in o.vertex_groups]
co=np.array([v.co[:] for v in o.data.vertices]); M=np.array(o.matrix_world)
co=co@M[:3,:3].T+M[:3,3]
W=np.zeros((len(co),len(names)))
for v in o.data.vertices:
    for g in v.groups: W[v.index,g.group]=g.weight
print(names); print("bbox",co.min(0),co.max(0))
# por faixa de y (frente<0) e z
for yb in [(-1,-0.05),(-0.05,0.05),(0.05,1)]:
  for zb in [(0.75,1.1),(0.6,0.75),(0.3,0.6)]:
    m=(co[:,1]>=yb[0])&(co[:,1]<yb[1])&(co[:,2]>=zb[0])&(co[:,2]<zb[1])
    if m.sum(): print(yb,zb,m.sum(),dict(zip(names,np.round(W[m].mean(0),2))))
