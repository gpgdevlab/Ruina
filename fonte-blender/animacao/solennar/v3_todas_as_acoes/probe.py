import sys, bpy
sys.path.insert(0,"/root/fb")
from solennar_anim_core import *
bpy.ops.wm.open_mainfile(filepath="/root/blends6/out/solennar/s_final.blend")
arm=bpy.data.objects["Solennar"]
rig=Rig(arm)
print("len",rig.len)
for b in ["pelvis","thigh_l","thigh_r","upperarm_l","upperarm_r","head","neck_01","spine_03","coroa","clavicle_l","clavicle_r"]:
    print(b, C(rig.H0[b]), rig.par[b])
print([o.name for o in bpy.data.objects])
for o in bpy.data.objects:
    if o.type=="MESH":
        print(o.name, len(o.data.vertices), [vg.name for vg in o.vertex_groups][:40], o.parent and o.parent.name, o.parent_type, o.parent_bone)
print("actions", sorted(a.name for a in bpy.data.actions))
for a in bpy.data.actions:
    print(a.name, a.frame_range[:], dict(a.items()) if a.keys() else "")
pb=arm.pose.bones
print({b.name:(b.bone.inherit_scale) for b in pb if b.bone.inherit_scale!='FULL'})
