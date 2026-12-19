names = ONLY or list(ACTS)
made = {n: ACTS[n]() for n in names}
arm.animation_data.action = None


def report(name, bone):
    a = bpy.data.actions[name]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    sc = bpy.context.scene; n = int(a.frame_range[1]); best = (-9, 0, 0)
    sc.frame_set(1); p0 = arm.pose.bones["pelvis"].head.copy()
    for f in range(1, n + 1, 2):
        sc.frame_set(f); pb = arm.pose.bones[bone]; m = (pb.head + pb.tail) / 2
        fw = -(m.y - p0.y)
        if fw > best[0]: best = (fw, (f - 1) // 2, m.z)
    print("ALCANCE %s %s: %.2f m no quadro %d (altura %.2f)" % (name, bone, best[0], best[1], best[2]))


for n, b in (("jab", "hand_r"), ("cross", "hand_l"), ("kick_front", "foot_l"), ("kick_round", "foot_l"),
             ("crouch_punch", "hand_l"), ("crouch_kick", "foot_l"), ("jump_kick", "foot_l"), ("jump_punch", "hand_l"),
             ("special", "hand_r")):
    if n in made: report(n, b)
arm.animation_data.action = None
for a in list(bpy.data.actions):
    if a.name not in ACTS: print("AVISO ação extra", a.name)
try:
    bpy.ops.file.make_paths_absolute()
except Exception as e:
    print("AVISO make_paths_absolute", e)
for im in bpy.data.images:
    if im.filepath: print("IMG", im.name, im.filepath, os.path.exists(bpy.path.abspath(im.filepath)))
tmp = BL + ".tmp.blend"
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
os.replace(tmp, BL)
print("SALVO", BL, len(bpy.data.actions), "acoes")
