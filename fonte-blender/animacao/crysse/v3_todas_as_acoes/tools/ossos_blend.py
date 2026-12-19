import bpy, sys
p = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=p)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
w = (0, None)
for a in bpy.data.actions:
    if not a.slots: continue
    arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1):
        bpy.context.scene.frame_set(f)
        for pb in arm.pose.bones:
            if pb.bone.length > 1e-4:
                d = abs(pb.length / pb.bone.length - 1)
                if d > w[0]: w = (d, "%s %s q%d" % (a.name, pb.name, f))
print("OSSOS_MAX %.1f%% %s" % (w[0] * 100, w[1]))
