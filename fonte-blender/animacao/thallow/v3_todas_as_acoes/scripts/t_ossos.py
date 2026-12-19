"""teste 1: comprimento dos ossos por quadro (no espaço do Root, ou seja, sem a escala da poça); e escala de ossos != 1."""
import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; sc = bpy.context.scene
names = [b.name for b in arm.data.bones if b.name not in ("Root", "adaga")]
pior_tot = 0; res = []
acts = sorted(a.name for a in bpy.data.actions if a.slots and not a.name.startswith("_"))
for an in acts:
    a = bpy.data.actions[an]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    pior = (0, "", 0); esc = 0
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1):
        sc.frame_set(f); RI = arm.pose.bones["Root"].matrix.inverted()
        for n in names:
            pb = arm.pose.bones[n]
            L = ((RI @ pb.tail) - (RI @ pb.head)).length
            e = abs(L / pb.bone.length - 1)
            if e > pior[0]: pior = (e, n, f)
            esc = max(esc, max(abs(s - 1) for s in pb.scale))
    res.append((an, pior, esc)); pior_tot = max(pior_tot, pior[0])
    print("OSSOS %-13s pior %.2f%% (%s q%d)  escala!=1: %.3f" % (an, 100 * pior[0], pior[1], pior[2], esc))
print("OSSOS_MAX %.2f%%" % (100 * pior_tot))
