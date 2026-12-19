import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath="/root/anim3/iskra/anim_v3.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]; sc=bpy.context.scene
caj=bpy.data.objects["Cajado"]
for an,f in (("special",17),("victory",41),("jab",1),("cross",11)):
    a=bpy.data.actions[an]; arm.animation_data.action=a; arm.animation_data.action_slot=a.slots[0]; sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get(); oe=caj.evaluated_get(dg); me=oe.to_mesh()
    co=np.array([v.co[:] for v in me.vertices]); M=np.array(oe.matrix_world); co=co@M[:3,:3].T+M[:3,3]
    h=arm.pose.bones["hand_r"].head
    print(an,f,"hand",tuple(round(x,2) for x in h),"staff min",co.min(0).round(2),"max",co.max(0).round(2), "hide",caj.hide_render, caj.hide_viewport)
    oe.to_mesh_clear()
