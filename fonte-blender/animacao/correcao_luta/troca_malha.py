import bpy,sys
bpy.ops.wm.open_mainfile(filepath=r"C:\home\claude\v4\novos\corr\b2n\cassio_v1.blend"); arm=next(o for o in bpy.data.objects if o.type=="ARMATURE" and "calf_l" in o.pose.bones)
for o in [o for o in bpy.data.objects if o.type=="MESH" and o.parent==arm]: bpy.data.objects.remove(o,do_unlink=True)
bpy.data.orphans_purge(do_recursive=False) if hasattr(bpy.data,"orphans_purge") else None
with bpy.data.libraries.load(r"C:\home\claude\v4\novos\cassio2.blend") as (a,b): b.objects=[n for n in a.objects]
n=0
for o in b.objects:
    if o is None: continue
    if o.type!="MESH": continue
    sc=o.matrix_basis.copy(); bpy.context.scene.collection.objects.link(o); o.parent=arm; o.matrix_basis=sc; n+=1
    for m in o.modifiers:
        if m.type=="ARMATURE": m.object=arm
for o in [o for o in bpy.data.objects if o.type=="ARMATURE" and o is not arm]: bpy.data.objects.remove(o,do_unlink=True)
for m in bpy.data.materials:
    if m.name.startswith("cassio_") and "." in m.name:
        v=bpy.data.materials.get(m.name.split(".")[0])
        if v and v.users==0: bpy.data.materials.remove(v); m.name=m.name.split(".")[0]
print("TROCA",n,[m.name for m in bpy.data.materials if m.users]); import os
bpy.ops.wm.save_as_mainfile(filepath=r"C:\home\claude\v4\novos\corr\b2n\cassio.blend")
