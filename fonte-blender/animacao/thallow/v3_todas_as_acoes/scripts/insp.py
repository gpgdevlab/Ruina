import bpy,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--")+1])
for o in bpy.data.objects:
    print("OBJ",o.name,o.type,o.parent.name if o.parent else None,o.parent_type, o.parent_bone, [m.type for m in o.modifiers], len(o.data.vertices) if o.type=="MESH" else "")
arm=bpy.data.objects["Thallow"]
for b in arm.data.bones:
    if b.inherit_scale!="FULL" or b.name.startswith("capa") or b.name in("Root","adaga"): print("BONE",b.name,b.inherit_scale,b.parent.name if b.parent else None, tuple(round(x,3) for x in b.head_local),round(b.length,3))
print("ACTS",[(a.name,tuple(a.frame_range),dict(a.items())) for a in bpy.data.actions])
print([ (i.name,i.filepath) for i in bpy.data.images])
