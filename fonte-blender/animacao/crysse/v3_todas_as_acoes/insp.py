import bpy,sys
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/crysse/anim.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
for b in arm.data.bones:
    if not any(k in b.name for k in ("index","middle","ring","pinky","thumb")):
        print(b.name, b.parent.name if b.parent else None, round(b.length,3), b.inherit_scale)
for o in bpy.data.objects: print("OBJ",o.name,o.type,o.parent.name if o.parent else None, o.parent_type, len(o.vertex_groups) if o.type=="MESH" else "")
for a in bpy.data.actions: print("ACT",a.name,a.frame_range[:], dict(a.items()) if a.keys() else "")
for im in bpy.data.images: print("IMG",im.name,im.filepath)
