import bpy, sys
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/vespera/v_final.blend")
arm=bpy.data.objects["Vespera"]
print("BONES", [(b.name, b.parent.name if b.parent else None, round(b.length,3), b.inherit_scale) for b in arm.data.bones if not any(k in b.name for k in ("index","middle","ring","pinky","thumb"))])
for o in bpy.data.objects:
    if o.type=="MESH":
        mods=[(m.type, getattr(m,'object',None) and m.object.name) for m in o.modifiers]
        print("MESH", o.name, len(o.data.vertices), o.parent and o.parent.name, o.parent_type, o.parent_bone, mods, len(o.vertex_groups), o.hide_render)
print("ACTIONS", sorted(a.name for a in bpy.data.actions))
print("IMAGES", [(i.name, i.filepath) for i in bpy.data.images])
