import bpy
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/iskra/anim_jogo.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
K=0.944
print("ARM",tuple(arm.matrix_world.translation), tuple(arm.scale))
for b in arm.data.bones:
    if b.name.startswith(("index","middle","ring","pinky","thumb","veu")): continue
    h=b.head_local; t=b.tail_local
    print("%-12s f=%.3f x=%.3f z=%.3f  len=%.3f"%(b.name,-h.y/K,h.x/K,h.z/K,(t-h).length/K))
# staff axis from Cajado verts
import numpy as np
o=bpy.data.objects["Cajado"]
co=np.array([v.co for v in o.data.vertices]); c=co.mean(0); u,s,vt=np.linalg.svd(co-c); ax=vt[0]
pr=(co-c)@ax; print("STAFF axis",ax, "range",pr.min(),pr.max(), "center",c)
