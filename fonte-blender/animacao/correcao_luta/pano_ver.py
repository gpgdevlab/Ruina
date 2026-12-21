import bpy,sys,re
cid,ent=sys.argv[-2:]; bpy.ops.wm.open_mainfile(filepath=ent)
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones)
STD=re.compile(r"^(Root|pelvis|spine_0\d|neck_01|head|clavicle|upperarm|lowerarm|hand|thigh|calf|foot|ball|index|middle|ring|pinky|thumb)")
ex=[b.name for b in arm.data.bones if not STD.match(b.name)]
out=[]
for o in bpy.data.objects:
    if o.type!="MESH" or o.hide_render: continue
    m=[s.material.name for s in o.material_slots if s.material]
    vg={g.index:g.name for g in o.vertex_groups}; w={}
    for v in o.data.vertices:
        for g in v.groups: w[vg.get(g.group,"?")]=w.get(vg.get(g.group,"?"),0)+g.weight
    out.append((o.name,len(o.data.vertices),[x.type for x in o.modifiers],o.parent_bone if o.parent_type=="BONE" else "",[(k) for k,_ in sorted(w.items(),key=lambda z:-z[1])[:5]],m[:4],bool(o.data.shape_keys)))
print("##",cid,"ossos extras",ex)
for x in sorted(out,key=lambda x:-x[1])[:14]: print("  ",*x)
