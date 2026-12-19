"""comprimento de cada osso por quadro (todas as ações) em relação ao repouso; escala dos ossos. uso: ... -- <blend>"""
import bpy, sys
blend = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=blend)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
IGN = {"frasco", "brilho"}          # frasco/brilho: escala 0 = escondido (liga/desliga o frasco), não é osso do corpo
sc = bpy.context.scene; pior = (0, "", "", 0); esc = (0, "", "", 0); inh = [b.name for b in arm.data.bones if b.inherit_scale != "FULL"]
for a in bpy.data.actions:
    if a.name.startswith("_") or not a.slots: continue
    arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1):
        sc.frame_set(f)
        for pb in arm.pose.bones:
            if pb.name in IGN or pb.parent and pb.parent.name in IGN: continue
            L = (pb.tail - pb.head).length; L0 = pb.bone.length
            d = abs(L / L0 - 1)
            if d > pior[0]: pior = (d, a.name, pb.name, f)
            s = max(abs(x - 1) for x in pb.scale)
            if s > esc[0]: esc = (s, a.name, pb.name, f)
print("OSSOS maior variação de comprimento: %.2f%% (%s, %s, quadro %d)" % (pior[0] * 100, pior[1], pior[2], pior[3]))
print("OSSOS maior escala diferente de 1: %.3f (%s, %s, quadro %d)" % esc)
print("OSSOS inherit_scale diferente de FULL:", inh or "nenhum")
