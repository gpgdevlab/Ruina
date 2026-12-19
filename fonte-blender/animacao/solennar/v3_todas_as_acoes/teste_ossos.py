import bpy, sys
from bpy_extras.anim_utils import action_get_channelbag_for_slot
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
arm = bpy.data.objects["Solennar"]; sc = bpy.context.scene
rest = {b.name: b.length for b in arm.data.bones}
inh = [b.name for b in arm.data.bones if b.inherit_scale != "FULL"]
pior = (0, "", "", 0); nscale = 0
for act in sorted(bpy.data.actions, key=lambda a: a.name):
    if not act.slots: continue
    cb = action_get_channelbag_for_slot(act, act.slots[0])
    nscale += sum(1 for c in cb.fcurves if c.data_path.endswith(".scale"))
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
        sc.frame_set(f)
        for pb in arm.pose.bones:
            r = (pb.tail - pb.head).length / rest[pb.name] - 1
            if abs(r) > abs(pior[0]): pior = (r, act.name, pb.name, f)
print(f"OSSOS: maior variação de comprimento = {pior[0]*100:.3f}% ({pior[1]} {pior[2]} f{pior[3]}); curvas de escala = {nscale}; inherit_scale != FULL: {inh or 'nenhum'}")
# distância coroa–cabeça (quanto a coroa se afasta da posição de repouso em relação à cabeça)
import mathutils
d0 = (arm.data.bones["coroa"].head_local - arm.data.bones["head"].head_local).length
mx = 0
for act in bpy.data.actions:
    if not act.slots: continue
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1, 3):
        sc.frame_set(f)
        P = arm.pose.bones
        loc = P["head"].matrix.inverted() @ P["coroa"].head
        rl = arm.data.bones["head"].matrix_local.inverted() @ arm.data.bones["coroa"].head_local
        mx = max(mx, (loc - rl).length)
print(f"COROA: desvio máximo em relação à cabeça = {mx*1000:.2f} mm (repouso coroa-cabeça {d0:.3f} m)")
