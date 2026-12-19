import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath="/root/anim3/iskra/anim_v3.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]; sc=bpy.context.scene
o=bpy.data.objects["Body"]; a=bpy.data.actions["crouch_kick"]; arm.animation_data.action=a; arm.animation_data.action_slot=a.slots[0]; sc.frame_set(9)
u=np.zeros(len(o.data.vertices),bool)
for p in o.data.polygons: u[list(p.vertices)]=True
dg=bpy.context.evaluated_depsgraph_get(); oe=o.evaluated_get(dg); me=oe.to_mesh()
co=np.array([v.co[:] for v in me.vertices]); idx=np.where(u)[0]; z=co[idx,2]; order=idx[np.argsort(z)[:5]]
names=[g.name for g in o.vertex_groups]
for i in order:
    v=o.data.vertices[i]; g=max(v.groups,key=lambda g:g.weight)
    print(i, co[i].round(3), names[g.group])
for b in ("calf_l","foot_l","ball_l","hand_l"): print(b, tuple(round(x,3) for x in arm.pose.bones[b].head))
