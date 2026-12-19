import bpy,sys
p=sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.open_mainfile(filepath=p)
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
print("ARM",arm.name,len(arm.data.bones))
print([b.name for b in arm.data.bones if not any(k in b.name for k in ("index","middle","ring","pinky","thumb"))])
for b in arm.data.bones:
    if b.inherit_scale!="FULL": print("INH",b.name,b.inherit_scale)
for a in sorted(bpy.data.actions,key=lambda a:a.name):
    print("ACT",a.name,tuple(a.frame_range),dict((k,a[k]) for k in a.keys() if k!="cycles"))
for o in bpy.data.objects:
    print("OBJ",o.name,o.type,o.parent.name if o.parent else None,[m.type for m in getattr(o,'modifiers',[])], len(o.vertex_groups) if o.type=="MESH" else "")
