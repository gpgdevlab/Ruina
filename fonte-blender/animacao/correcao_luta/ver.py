import bpy,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
for o in bpy.data.objects:
    if o.type=="ARMATURE": print("ARM",o.name,o.matrix_world.to_translation(),o.scale[:],[(b.name,[c.type for c in b.constraints]) for b in o.pose.bones if b.constraints][:6],[b.name for b in o.pose.bones if any(k in b.name for k in("pelvis","thigh","calf","foot","ball","root"))])
a=bpy.data.actions["walk_fwd"]; print("ACT",tuple(a.frame_range),sorted({f.data_path for f in a.layers[0].strips[0].channelbags[0].fcurves})[:60])
