import bpy,sys
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/quillon/anim.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
print("ARM",arm.name)
for o in bpy.data.objects:
    print("OBJ",o.name,o.type,o.parent.name if o.parent else None,o.parent_type,o.parent_bone,[m.type for m in getattr(o,'modifiers',[])], len(o.data.vertices) if o.type=="MESH" else "")
for b in arm.data.bones:
    print("B",b.name,b.parent.name if b.parent else None,round(b.length,3),b.inherit_scale, tuple(round(x,3) for x in b.head_local))
print([a.name for a in bpy.data.actions])
print(bpy.data.filepath, [i.filepath for i in bpy.data.images])
