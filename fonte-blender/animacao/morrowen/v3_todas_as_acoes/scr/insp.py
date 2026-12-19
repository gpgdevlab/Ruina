import sys, bpy
NO_MAIN=True
g={"NO_MAIN":True,"__name__":"lib"}
exec(open("/root/fb/morrowen_anim_sf.py").read(), g)
for path in ["/root/blends6/out/morrowen/m_final.blend","/root/anim_out/morrowen/anim_novo.blend"]:
    bpy.ops.wm.open_mainfile(filepath=path)
    arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
    print("==",path, arm.name, [ (o.name,o.type,o.parent.name if o.parent else None, o.hide_render) for o in bpy.data.objects])
    print({a.name:tuple(a.frame_range) for a in bpy.data.actions})
    B=arm.data.bones
    print("bones", len(B), [b.name for b in B if b.inherit_scale!='FULL'])
    for n in ["pelvis","spine_01","spine_03","neck_01","head","upperarm_l","upperarm_r","lowerarm_l","hand_l","thigh_l","thigh_r","calf_l","foot_l","ball_l"]:
        print(n, tuple(round(x,3) for x in B[n].head_local), round(B[n].length,3))
    print([b.name for b in B if not b.name.split('_')[0] in ('index','middle','ring','pinky','thumb')])
    rig=g["Rig"](arm)
    for f in (1,):
        P=g["extract"](rig,"idle",f); print("IDLE",P)
    print("len", rig.len)
