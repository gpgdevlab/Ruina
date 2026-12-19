"""teste 1: comprimento de cada osso (cabeça->cauda no espaço de pose) em todos os quadros de todas as ações vs repouso.
uso: bvenv python ossos3d.py -- <blend>"""
import bpy, sys
bl = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=bl)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
sc = bpy.context.scene
rest = {b.name: b.length for b in arm.data.bones}
pior = (0, "", "", 0)
for a in bpy.data.actions:
    if not a.slots: continue
    arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1):
        sc.frame_set(f)
        for pb in arm.pose.bones:
            d = abs((pb.tail - pb.head).length / rest[pb.name] - 1)
            if d > pior[0]: pior = (d, a.name, pb.name, f)
print("OSSOS pior variação de comprimento: %.4f%% (%s %s quadro %d)" % (pior[0] * 100, pior[1], pior[2], pior[3]))
