import bpy,sys
p=sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.open_mainfile(filepath=p)
for o in bpy.data.objects: print("OBJ",o.name,o.type,o.parent.name if o.parent else None,o.parent_type,[m.type for m in getattr(o,'modifiers',[])], len(o.data.vertices) if o.type=='MESH' else '')
print("ACTIONS",[(a.name,tuple(a.frame_range)) for a in bpy.data.actions])
print("IMAGES",[(i.name,i.filepath,i.packed_file is not None) for i in bpy.data.images])
print("TEXTS",[t.name for t in bpy.data.texts])
print("MATS",[m.name for m in bpy.data.materials])
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
print("BONES",len(arm.data.bones),[b.name for b in arm.data.bones if not b.name.startswith(("index","middle","ring","pinky","thumb"))])
print("INH",[(b.name,b.inherit_scale) for b in arm.data.bones if b.inherit_scale!='FULL'])
print("SCENE",bpy.context.scene.render.fps, dict(arm.items()) if arm.keys() else {}, [k for k in bpy.context.scene.keys()])
