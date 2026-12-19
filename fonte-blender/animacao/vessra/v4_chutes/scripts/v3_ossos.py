"""Teste 1: comprimento de cada osso em cada quadro de cada ação x repouso (3D). uso: v3_ossos.py -- <blend>"""
import sys, bpy
bl = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=bl)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
sc = bpy.context.scene
rest = {b.name: (b.tail_local - b.head_local).length for b in arm.data.bones}
names = [b.name for b in arm.data.bones if b.use_deform or b.name.startswith(("capa", "adaga"))]
worst = {}; tot = 0
for a in sorted(bpy.data.actions, key=lambda x: x.name):
    if not a.slots: continue
    arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    f0, f1 = int(a.frame_range[0]), int(a.frame_range[1]); w = (0, "")
    for f in range(f0, f1 + 1, 2):
        sc.frame_set(f)
        for n in names:
            pb = arm.pose.bones[n]; L = (pb.tail - pb.head).length
            dv = abs(L / max(rest[n], 1e-6) - 1)
            sx = max(abs(s - 1) for s in pb.scale)
            dv = max(dv, sx)
            if dv > w[0]: w = (dv, n)
    worst[a.name] = w; tot = max(tot, w[0])
    print(f"{a.name:13s} maior variação de comprimento {w[0]*100:.2f}% ({w[1]})")
print("MAIOR %.2f%%" % (tot * 100), "OK" if tot <= 0.03 else "FALHA")
