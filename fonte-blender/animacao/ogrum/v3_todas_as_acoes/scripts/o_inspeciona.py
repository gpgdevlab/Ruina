import bpy, sys
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/ogrum/o_final.blend")
arm = bpy.data.objects["Ogrum"]
print("BONES", [ (b.name, round(b.length,3), b.inherit_scale) for b in arm.data.bones if not any(x in b.name for x in ("index","middle","ring","pinky","thumb"))])
for o in bpy.data.objects:
    if o.type=="MESH":
        mods=[m.type for m in o.modifiers]
        print("OBJ", o.name, len(o.data.vertices), o.parent.name if o.parent else None, o.parent_type, o.parent_bone, mods, [g.name for g in o.vertex_groups][:30])
print("ACTS", sorted(a.name for a in bpy.data.actions))
print("IMGS", [(i.name, i.filepath) for i in bpy.data.images][:20])
