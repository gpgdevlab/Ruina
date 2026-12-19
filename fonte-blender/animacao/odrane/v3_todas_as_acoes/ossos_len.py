"""Teste 1: comprimento dos ossos (deform) por quadro, em todas as ações. uso: ossos_len.py -- <blend>"""
import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
rest = {b.name: b.length for b in arm.data.bones}
sc = bpy.context.scene; pior_g = (0, "", "", 0); escalas = 0
for act in sorted(bpy.data.actions, key=lambda a: a.name):
    if not act.slots: continue
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    pior = (0, "", 0)
    for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
        sc.frame_set(f)
        for pb in arm.pose.bones:
            if not pb.bone.use_deform: continue
            L = (pb.tail - pb.head).length; d = abs(L / rest[pb.name] - 1)
            if d > pior[0]: pior = (d, pb.name, f)
            if any(abs(s - 1) > 1e-4 for s in pb.scale): escalas += 1
    print("LEN %-13s maior variação %.2f%% (%s q%d)" % (act.name, pior[0] * 100, pior[1], pior[2]))
    if pior[0] > pior_g[0]: pior_g = (pior[0], act.name, pior[1], pior[2])
print("LEN_TOTAL maior variação %.2f%% em %s/%s q%d; chaves de escala != 1 em ossos deform: %d" % (pior_g[0] * 100, *pior_g[1:], escalas))
