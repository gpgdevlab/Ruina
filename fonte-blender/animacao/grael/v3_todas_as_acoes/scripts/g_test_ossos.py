"""comprimento dos ossos por quadro (3D): maior variação em % por ação. uso: python g_test_ossos.py -- <blend>"""
import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
mw = arm.matrix_world
bones = [b.name for b in arm.data.bones if not b.name.startswith(("index", "middle", "ring", "pinky", "thumb"))]
rest = {b: arm.data.bones[b].length for b in bones}
pior_g = 0
for act in sorted(bpy.data.actions, key=lambda a: a.name):
    if not act.slots: continue
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    pior = (0, "", 0)
    for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1, 2):
        bpy.context.scene.frame_set(f)
        for b in bones:
            pb = arm.pose.bones[b]
            L = ((mw @ pb.tail) - (mw @ pb.head)).length
            d = abs(L / rest[b] - 1) * 100
            if d > pior[0]: pior = (d, b, f)
    pior_g = max(pior_g, pior[0])
    print("OSSO %-13s maior variação %.2f%% (%s, quadro %d)" % (act.name, *pior))
print("OSSO_MAX %.2f%%" % pior_g)
