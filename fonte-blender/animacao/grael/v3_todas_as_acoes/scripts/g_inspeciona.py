import bpy,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--")+1])
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
print("ARM",arm.name,len(arm.data.bones))
print([b.name for b in arm.data.bones if not b.name.startswith(("index","middle","ring","pinky","thumb"))])
print("inherit_scale",[ (b.name,b.inherit_scale) for b in arm.data.bones if b.inherit_scale!="FULL"])
for o in bpy.data.objects:
    if o.type=="MESH":
        mods=[m.type for m in o.modifiers]
        print("MESH",o.name,o.parent.name if o.parent else None,o.parent_type,o.parent_bone,mods,len(o.data.vertices),[m.name for m in o.data.materials])
for a in bpy.data.actions:
    print("ACT",a.name,a.frame_range[:],dict(a.items()) if a.keys() else "")
print("IMGS",[(i.name,i.filepath) for i in bpy.data.images][:20])
