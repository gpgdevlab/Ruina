import bpy, numpy as np, sys
bpy.ops.wm.open_mainfile(filepath="/root/anim3/iskra/anim_v3.blend")
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]; sc=bpy.context.scene
objs=[o for o in bpy.data.objects if o.type=="MESH" and o.name not in ("Cajado","Veu")]
USED={}
for o in objs:
    u=np.zeros(len(o.data.vertices),bool)
    for p_ in o.data.polygons: u[list(p_.vertices)]=True
    USED[o.name]=u
for an in sys.argv[sys.argv.index("--")+1:]:
    a=bpy.data.actions[an]; arm.animation_data.action=a; arm.animation_data.action_slot=a.slots[0]; res=[]
    for f in range(1,int(a.frame_range[1])+1,2):
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); best=(9,"")
        for o in objs:
            oe=o.evaluated_get(dg); me=oe.to_mesh(); co=np.array([v.co[:] for v in me.vertices]); M=np.array(oe.matrix_world)
            z=(co[USED[o.name]]@M[:3,:3].T+M[:3,3])[:,2]; i=z.argmin()
            if z[i]<best[0]: best=(z[i],o.name)
            oe.to_mesh_clear()
        fl=min(arm.pose.bones["foot_l"].head.z, arm.pose.bones["foot_r"].head.z)
        res.append("%.2f/%.2f%s"%(best[0],fl,best[1][0]))
    print(an," ".join(res))
