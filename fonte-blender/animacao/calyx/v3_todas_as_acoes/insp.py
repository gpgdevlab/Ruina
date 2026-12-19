import bpy, sys
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/calyx/anim.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
print("ARM",arm.name, len(arm.data.bones))
for b in arm.data.bones:
    print(b.name, b.parent.name if b.parent else None, tuple(round(x,3) for x in b.head_local), tuple(round(x,3) for x in b.tail_local), b.inherit_scale, b.use_deform)
for o in bpy.data.objects:
    if o.type=="MESH": print("MESH",o.name,o.parent.name if o.parent else None,o.parent_type,o.parent_bone,[m.type for m in o.modifiers],len(o.data.vertices),[vg.name for vg in o.vertex_groups][:8])
print([a.name for a in bpy.data.actions])
for a in bpy.data.actions: print(a.name, a.frame_range[:], dict(a.items()) if a.keys() else "")
