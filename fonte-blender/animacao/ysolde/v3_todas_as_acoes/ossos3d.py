"""Comprimento 3D de cada osso deformante por quadro, em todas as ações (variação máxima em % do repouso) e escala."""
import bpy, sys
bp = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=bp)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
rest = {b.name: b.length for b in arm.data.bones}
names = [b.name for b in arm.data.bones if b.use_deform]
pior = 0; esc = 0
for a in sorted(bpy.data.actions, key=lambda a: a.name):
    if not a.slots: continue
    arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    pa = (0, "")
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1):
        bpy.context.scene.frame_set(f)
        for n in names:
            pb = arm.pose.bones[n]; L = (pb.tail - pb.head).length
            d = abs(L / rest[n] - 1) * 100
            if d > pa[0]: pa = (d, f"{n} q{f}")
            s = max(abs(x - 1) for x in pb.matrix.to_scale())
            esc = max(esc, s)
    pior = max(pior, pa[0])
    print(f"OSSO {a.name:13s} maior variação {pa[0]:.2f}% ({pa[1]})")
print(f"OSSOS pior {pior:.2f}%  escala máxima fora de 1,0: {esc:.4f}")
