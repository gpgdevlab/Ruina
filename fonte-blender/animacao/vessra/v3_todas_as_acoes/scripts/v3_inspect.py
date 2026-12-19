import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/vessra_novo/v_anim.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
print("ARM",arm.name,len(arm.data.bones))
for b in arm.data.bones:
    if b.name.startswith(("capa","spine","pelvis","adaga","clav")) or "saia" in b.name: print(" ",b.name,b.parent.name if b.parent else None,tuple(round(x,3) for x in b.head_local),tuple(round(x,3) for x in b.tail_local), b.inherit_scale)
for o in bpy.data.objects:
    if o.type=="MESH": print("MESH",o.name,len(o.data.vertices),o.parent.name if o.parent else None,o.parent_type,[m.type for m in o.modifiers],o.hide_render, [m.name for m in o.data.materials])
o=bpy.data.objects["Vessra_Lenco"]
gi={g.index:g.name for g in o.vertex_groups}
co=np.array([v.co for v in o.data.vertices]); M=np.array(o.matrix_world)
co=co@M[:3,:3].T+M[:3,3]
cnt={}
for v in o.data.vertices:
    ws=sorted([(g.weight,gi[g.group]) for g in v.groups if g.weight>0.01],reverse=True)
    key=tuple(n for w,n in ws[:3])
    cnt[key]=cnt.get(key,0)+1
for k,c in sorted(cnt.items(),key=lambda x:-x[1])[:15]: print(c,k)
print("bbox",co.min(0),co.max(0))
for nm in ("capa_1","capa_2"):
    g=o.vertex_groups[nm].index
    sel=[v.index for v in o.data.vertices for gg in v.groups if gg.group==g and gg.weight>0.5]
    c=co[sel]; print(nm,len(sel),c.min(0).round(3),c.max(0).round(3))
print(sorted(a.name for a in bpy.data.actions))
for a in bpy.data.actions: print(a.name, a.frame_range[:], dict(a.items()) if a.keys() else "")
